"""The read path (design.md, section 4). Runs on every user message. No model call."""
import re
import time

import numpy as np

from . import config, embed, store

SHOW_ALL = re.compile(
    r"what (do|did) you (remember|know|have)\b.*\babout me|what have you (saved|stored|remembered)"
    r"|show (me )?(my|your) (saved )?memor",
    re.IGNORECASE,
)
_WORD = re.compile(r"[^\W\d_]{3,}", re.UNICODE)
_STOP = set("""
the and for are but not you all any can had her was one our out day get has him his how its may new now
old see two way who did yes use with that this from have they will your what when make like time just
know take into year some them than then look only come over also back after work first well even want
because these give most about would there their which could other were been more very much many such
each does doing being here where why should lives live runs uses used using gives give keep keeps
answers answer reply replies prefers prefer relevant leave left going plans plan needs need wants
""".split())


def _terms(text):
    return {w.lower().rstrip("s") for w in _WORD.findall(text)} - _STOP


def _names(text):
    """Capitalised words that are not the first word: a cheap test for proper nouns."""
    words = _WORD.findall(text)
    return {w.lower().rstrip("s") for w in words[1:] if w[0].isupper()}


def _boost_terms(memories):
    """Per memory: its names, plus terms no other memory of this user contains."""
    terms = [_terms(m["text"]) for m in memories]
    out = []
    for i, m in enumerate(memories):
        others = set().union(*(t for j, t in enumerate(terms) if j != i)) if len(terms) > 1 else set()
        out.append(_names(m["text"]) | {t for t in terms[i] - others if len(t) >= 4})
    return out


def score(memories, message):
    """Embedding similarity plus a keyword boost, for every memory. Returns a list of dicts."""
    if not memories:
        return []
    query = embed.one(message)
    matrix = np.stack([m["embedding"] for m in memories])
    cosines = matrix @ query
    query_terms = _terms(message)
    out = []
    for m, cos, terms in zip(memories, cosines, _boost_terms(memories)):
        boost = config.KEYWORD_BOOST if terms & query_terms else 0.0
        out.append({"memory": m, "cosine": float(cos), "boost": boost, "score": float(cos) + boost})
    return out


def retrieve(db, user_id, message, today, log=True):
    start = time.perf_counter()
    memories = store.live_memories(db, user_id, today)
    prefs = [m for m in memories if m["kind"] == "PREF"]
    others = [m for m in memories if m["kind"] != "PREF"]
    show_all = bool(SHOW_ALL.search(message))
    scored = score(others, message)
    if show_all:
        facts = scored
    else:
        facts = [
            s for s in scored
            if s["score"] >= (config.SENS_THRESHOLD if s["memory"]["sens"] != "0" else config.REL_THRESHOLD)
        ]
        facts = sorted(facts, key=lambda s: -s["score"])[: config.MAX_FACTS]
    latency_ms = (time.perf_counter() - start) * 1000
    if log:
        store.log(db, "retrieve", "show_all" if show_all else "context", user_id=user_id,
                  latency_ms=round(latency_ms, 2), reason=f"prefs={len(prefs)} facts={len(facts)}")
        for s in facts:
            store.log(db, "retrieve", "use", user_id=user_id, memory_id=s["memory"]["id"],
                      score=round(s["score"], 3))
        db.commit()
    return {"prefs": prefs, "facts": facts, "scored": scored, "show_all": show_all,
            "latency_ms": latency_ms, "block": context_block(prefs, facts, show_all)}


def context_block(prefs, facts, show_all=False):
    """The text handed to the assistant alongside the user's message."""
    if not prefs and not facts:
        return ""
    lines = []
    if show_all:
        lines.append("The user asked what you remember. This is everything stored about them:")
        lines += [f"- {m['text']}" for m in prefs] + [f"- {s['memory']['text']}" for s in facts]
        return "\n".join(lines)
    if prefs:
        lines.append("How this user wants you to answer (always follow):")
        lines += [f"- {m['text']}" for m in prefs]
    if facts:
        lines.append("Things you know about this user that may be relevant to this message. Use them "
                     "only if they help. Do not mention that you remember them unless asked, and do "
                     "not bring up anything that is not relevant:")
        lines += [f"- {s['memory']['text']}" for s in facts]
    return "\n".join(lines)
