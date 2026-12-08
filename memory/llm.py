"""Model calls behind one small wrapper: try each provider in order, fail closed.

Order is set in config.PROVIDERS (Claude Haiku first, Gemini Flash as fallback).
Both go through their official SDKs; no routing library.
"""
import json
import os
import time

import anthropic
from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types

from . import config


class LLMError(Exception):
    pass


class RateLimited(LLMError):
    """Rate limited or overloaded: do not retry the same provider; move to the next one."""


_clients = {}


def _claude():
    if "claude" not in _clients:
        _clients["claude"] = anthropic.Anthropic()
    return _clients["claude"]


def _gemini():
    if "gemini" not in _clients:
        _clients["gemini"] = genai.Client(
            api_key=os.environ["GEMINI_API_KEY"],
            http_options=genai_types.HttpOptions(timeout=60_000),
        )
    return _clients["gemini"]


def _debug(kind, payload):
    if not config.DEBUG:
        return
    config.DEBUG_DIR.mkdir(exist_ok=True)
    with open(config.DEBUG_DIR / "llm.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"kind": kind, **payload}, ensure_ascii=False) + "\n")


# --- Claude -----------------------------------------------------------------

def _claude_json(system, user, schema):
    try:
        response = _claude().messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=config.EXTRACT_MAX_TOKENS,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={
                "effort": config.EXTRACT_EFFORT,
                "format": {"type": "json_schema", "schema": schema},
            },
        )
    except anthropic.RateLimitError as e:
        raise RateLimited(str(e)) from e
    except anthropic.APIError as e:
        raise LLMError(f"{type(e).__name__}: {e}") from e
    if response.stop_reason in ("refusal", "max_tokens"):
        raise LLMError(f"stopped: {response.stop_reason}")
    text = next((b.text for b in response.content if b.type == "text"), "")
    return json.loads(text), response.usage.input_tokens, response.usage.output_tokens


def _claude_text(system, messages):
    response = _claude().messages.create(
        model=config.CLAUDE_MODEL, max_tokens=2000, system=system, messages=messages,
        output_config={"effort": "low"},
    )
    return "".join(b.text for b in response.content if b.type == "text")


# --- Gemini -----------------------------------------------------------------

def _gemini_error(e):
    if getattr(e, "code", None) in (429, 503):   # rate limited or overloaded
        return RateLimited(str(e)[:200])
    return LLMError(f"{type(e).__name__}: {str(e)[:200]}")


def _gemini_json(system, user, schema):
    try:
        response = _gemini().models.generate_content(
            model=config.GEMINI_MODEL,
            contents=user,
            config=genai_types.GenerateContentConfig(
                system_instruction=system,
                response_mime_type="application/json",
                response_json_schema=schema,
            ),
        )
    except genai_errors.APIError as e:
        raise _gemini_error(e) from e
    if not response.text:
        raise LLMError("empty response")
    usage = response.usage_metadata
    tokens_out = (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0)
    return json.loads(response.text), usage.prompt_token_count or 0, tokens_out


def _gemini_text(system, messages):
    contents = [
        genai_types.Content(role="model" if m["role"] == "assistant" else "user",
                            parts=[genai_types.Part(text=m["content"])])
        for m in messages
    ]
    response = _gemini().models.generate_content(
        model=config.GEMINI_MODEL, contents=contents,
        config=genai_types.GenerateContentConfig(system_instruction=system),
    )
    return response.text or ""


# --- Routing ----------------------------------------------------------------

_PROVIDERS = {
    "gemini": ("GEMINI_API_KEY", lambda: config.GEMINI_MODEL, _gemini_json, _gemini_text),
    "claude": ("ANTHROPIC_API_KEY", lambda: config.CLAUDE_MODEL, _claude_json, _claude_text),
}


def providers():
    """Configured providers that have a key, in order."""
    return [(_PROVIDERS[name][1](), *_PROVIDERS[name][2:])
            for name in config.PROVIDERS if name in _PROVIDERS and os.environ.get(_PROVIDERS[name][0])]


def complete_json(system, user, schema):
    """Returns (data, meta). A provider gets two attempts unless it is rate limited.
    Raises LLMError if every provider fails, so the caller stores nothing."""
    last = None
    for model, call_json, _ in providers():
        for _attempt in range(2):
            start = time.perf_counter()
            try:
                data, tokens_in, tokens_out = call_json(system, user, schema)
            except RateLimited as e:
                last = e
                break
            except (LLMError, json.JSONDecodeError) as e:
                last = e
                continue
            meta = {"model": model, "tokens_in": tokens_in, "tokens_out": tokens_out,
                    "latency_ms": round((time.perf_counter() - start) * 1000)}
            _debug("extract", {"user": user, "response": data, **meta})
            return data, meta
    raise LLMError(f"no provider succeeded: {last!r}" if last else "no model API key is configured")


def complete_text(system, messages):
    last = None
    for _model, _, call_text in providers():
        try:
            return call_text(system, messages)
        except (anthropic.APIError, genai_errors.APIError) as e:
            last = e
    raise LLMError(f"no provider succeeded: {last!r}")
