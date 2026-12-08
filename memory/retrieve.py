"""The read path (design.md, section 4). Runs on every user message. No model call."""
import re
import time
from collections import Counter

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
# Words of asking, not of subject. Without these, "Help me write an email" matched a memory
# whose hint said "study help" and pulled it into an unrelated message.
_STOP |= set("""
help helps helped helping write writes writing wrote written make makes making made tell tells show
shows find finds explain explains idea ideas tip tips advice suggest suggests suggestion suggestions
recommend recommends recommendation recommendations question questions good best better option options
thing things please thanks thank some few general
""".split())


def stem(word):
    """A light stemmer: plurals, -ing and -ed. Enough to match run/running, meal/meals."""
    w = word.lower()
    if w.endswith("ies") and len(w) > 4:
        w = w[:-3] + "y"
    elif w.endswith("es") and w[:-2].endswith(("s", "x", "z", "ch", "sh")):
        w = w[:-2]
    elif w.endswith("s") and not w.endswith("ss") and len(w) > 3:
        w = w[:-1]
    for suffix in ("ing", "ed"):
        if w.endswith(suffix) and len(w) - len(suffix) >= 3:
            w = w[: -len(suffix)]
            if len(w) > 3 and w[-1] == w[-2] and w[-1] not in "aeiou":
                w = w[:-1]
            break
    return w


def _terms(text):
    return {stem(w) for w in _WORD.findall(text) if w.lower() not in _STOP}


def _names(text):
    """Capitalised words that are not the first word: a cheap test for proper nouns."""
    words = _WORD.findall(text)
    return {stem(w) for w in words[1:] if w[0].isupper()}


def _boost_terms(memories):
    """Per memory, the terms that earn a keyword boost when the message contains them:
    its names, terms no other memory of this user contains, and the terms of its hint.

    The hint terms matter most for a memory whose fact is far from everyday wording.
    "Has type 2 diabetes" scores 0.13 against "what should I eat before my long run?"
    even with a hint about meals and running, because the fact dominates the embedding."""
    terms = [_terms(m["text"]) for m in memories]
    # One count over all memories, not each memory against every other: the pairwise
    # version took 180 ms for a user with 1000 memories.
    seen_in = Counter(t for ts in terms for t in ts)
    out = []
    for i, m in enumerate(memories):
        rare = {t for t in terms[i] if seen_in[t] == 1 and len(t) >= 4}
        out.append(_names(m["text"]) | rare | _terms(m["hint"]))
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
    # Safety facts (constraint "hard", stored only with the user's say) are applied to every
    # message. For these a miss is the harm, and no relevance score can promise there is none.
    safety = [m for m in memories if m["kind"] != "PREF" and m["level"] == "hard"]
    others = [m for m in memories if m["kind"] != "PREF" and m["level"] != "hard"]
    show_all = bool(SHOW_ALL.search(message))
    scored = score(others, message)
    if show_all:
        facts = scored
    else:
        facts = [s for s in scored if s["score"] >= _threshold(s["memory"])]
        facts = sorted(facts, key=lambda s: -s["score"])[: config.MAX_FACTS]
    latency_ms = (time.perf_counter() - start) * 1000
    if log:
        store.log(db, "retrieve", "show_all" if show_all else "context", user_id=user_id,
                  latency_ms=round(latency_ms, 2),
                  reason=f"prefs={len(prefs)} safety={len(safety)} facts={len(facts)}")
        for m in safety:
            store.log(db, "retrieve", "use", user_id=user_id, memory_id=m["id"], reason="safety")
        for s in facts:
            store.log(db, "retrieve", "use", user_id=user_id, memory_id=s["memory"]["id"],
                      score=round(s["score"], 3))
        db.commit()
    return {"prefs": prefs, "safety": safety, "facts": facts, "scored": scored, "show_all": show_all,
            "latency_ms": latency_ms, "block": context_block(prefs, facts, show_all, safety)}


def _threshold(memory):
    """A soft constraint the user agreed to keep is there to be used, so it gets the ordinary
    bar. Other sensitive memories need a higher score before they are brought in."""
    if memory["sens"] == "0" or memory["level"] == "soft":
        return config.REL_THRESHOLD
    return config.SENS_THRESHOLD


def context_block(prefs, facts, show_all=False, safety=()):
    """The text handed to the assistant alongside the user's message."""
    if not prefs and not facts and not safety:
        return ""
    lines = []
    if show_all:
        lines.append("The user asked what you remember. This is everything stored about them:")
        lines += [f"- {m['text']}" for m in list(prefs) + list(safety)] + [f"- {s['memory']['text']}" for s in facts]
        return "\n".join(lines)
    if safety:
        lines.append("Safety: whatever you suggest must be safe for this user given the following. Apply "
                     "it silently. Do not mention these facts, or that you remember them, unless the "
                     "user raises the subject or your answer has to change because of them:")
        lines += [f"- {m['text']}" for m in safety]
    if prefs:
        lines.append("How this user wants you to answer (always follow):")
        lines += [f"- {m['text']}" for m in prefs]
    if facts:
        lines.append("Things you know about this user that may be relevant to this message. Use them "
                     "only if they help. Do not mention that you remember them unless asked, and do "
                     "not bring up anything that is not relevant:")
        lines += [f"- {s['memory']['text']}" for s in facts]
    return "\n".join(lines)
