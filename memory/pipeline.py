"""The write path (design.md, section 3): one conversation in, memory changes out."""
from datetime import date, timedelta

import numpy as np

from . import config, embed, extract, llm, policy, store


def _ref(conv, i):
    return f"{conv['conversation_id']}.m{i}"


def wipe(db, user_id, conversation_id=None):
    """Erase everything remembered about a user, and their open offers. Returns the number erased."""
    memories = store.live_memories(db, user_id, "0000-00-00")   # every row, expired or not
    for m in memories:
        store.delete_memory(db, m)
        store.log(db, "forget", "delete", user_id, conversation_id, m["id"], reason="delete_all")
    store.clear_pending(db, user_id)
    return len(memories)


def process(db, conv, force=False, consent=None, hold_wipe=False):
    """Run the write path on one conversation. Returns a summary of what happened.

    `consent` is an answered offer (a row of the pending table). The conversation is then
    read again only to store what the user agreed to: nothing else in it is touched.

    `hold_wipe` is for a live chat: a request to forget everything is reported in the flags
    (`wipe_requested`) and not carried out, so the chat can ask the user to confirm first.
    A conversation processed after it has ended has nobody to ask, and the wipe is done.
    """
    cid, uid = conv["conversation_id"], conv["user_id"]
    today = conv["started_at"][:10]
    out = {"conversation": cid, "user": uid, "added": 0, "updated": 0, "deleted": 0,
           "rejected": [], "offers": 0, "flags": [], "status": "done"}

    if store.conversation_status(db, cid) == "done" and not force and not consent:
        out["status"] = "already_done"
        return out

    whole, hidden = store.excluded(db, uid, cid)
    if whole:  # a do-not-save conversation is never read again
        out["flags"].append("do_not_save")
        if not consent:
            store.mark_conversation(db, conv, "done")
        db.commit()
        return out

    if not consent:
        for memory_id in store.purge_expired(db, uid, today):
            store.log(db, "store", "expire", uid, cid, memory_id)
        store.purge_pending(db, uid, today)
    memories = store.live_memories(db, uid, today)

    user_turn = extract.render(conv, memories, hidden)
    if consent:
        user_turn += extract.consent_note(consent["messages"], consent["sens"])
    try:
        data, meta = llm.complete_json(extract.SYSTEM, user_turn, extract.SCHEMA)
    except llm.LLMError as e:
        store.log(db, "extract", "fail", uid, cid, reason=str(e)[:120])
        if not consent:
            store.mark_conversation(db, conv, "failed")
        db.commit()
        out["status"] = "failed"
        return out
    store.log(db, "extract", "consent_call" if consent else "call", uid, cid, **meta)

    blocked = None
    if consent:
        # Only what the user agreed to: adds and updates of that category from those messages.
        wanted = set(consent["messages"])
        data["operations"] = [op for op in data["operations"]
                              if op["op"] != "delete" and op["sens"] == consent["sens"] and wanted & set(op["src"])]
        for op in data["operations"]:
            op["explicit"] = True
    else:
        for s in data["skipped"]:
            store.log(db, "extract", "skip", uid, cid, reason=s["why"], src=_ref(conv, s["src"]))
        blocked = "not_owner" if data["not_owner"] else "do_not_save" if data["do_not_save"] else None
        if blocked:
            out["flags"].append(blocked)
        if data["do_not_save"]:
            store.exclude(db, uid, cid, None, "do_not_save")
        if data["delete_all"] and not data["not_owner"]:
            if hold_wipe:
                out["flags"].append("wipe_requested")
            else:
                out["flags"].append("delete_all")
                out["deleted"] += wipe(db, uid, cid)
                memories = []

        if data["forget_unmatched"] and not data["not_owner"]:
            # The user wants something gone that is not stored. It may be what an open offer
            # is waiting on, and an offer holds no text to compare with, so this user's open
            # offers are dropped: better to lose an offer than to ask about a thing they
            # asked to have forgotten.
            dropped = store.clear_pending(db, uid)
            store.log(db, "forget", "no_match", uid, cid, reason=f"offers_dropped={dropped}")

    by_number = {i: m for i, m in enumerate(memories, 1)}
    gone = set()
    current = {m["id"]: m["text"] for m in memories}   # for the duplicate check

    for op in data["operations"]:
        src = ",".join(_ref(conv, i) for i in op["src"])
        target = by_number.get(op["target"])
        if target is not None and target["id"] in gone:
            target = None

        if op["op"] == "delete":
            if data["not_owner"]:   # only the owner may delete
                store.log(db, "check", "reject", uid, cid, reason="not_owner", src=src)
                continue
            if target is None:
                dropped = store.clear_pending(db, uid)   # as for forget_unmatched above
                store.log(db, "forget", "no_match", uid, cid, src=src, reason=f"offers_dropped={dropped}")
                continue
            store.delete_memory(db, target)
            for i in op["src"]:
                store.exclude(db, uid, cid, i, "forget")
            gone.add(target["id"])
            current.pop(target["id"], None)
            store.log(db, "forget", "delete", uid, cid, target["id"], src=src)
            out["deleted"] += 1
            continue

        trimmed = [] if blocked else policy.trim_hint(op)
        reason = blocked or policy.check(op, conv, today)
        if not reason and trimmed:
            store.log(db, "check", "hint_trimmed", uid, cid, reason=",".join(sorted(set(trimmed))), src=src)
        if reason == "consent_needed":
            # Not stored. The user is asked later; only a pointer to their message is kept.
            expires = (date.fromisoformat(today) + timedelta(days=config.OFFER_DAYS)).isoformat()
            store.add_pending(db, uid, cid, op["src"], op["sens"], op["constraint"], today, expires)
            store.log(db, "check", "offer", uid, cid, reason=f"{op['sens']}_{op['constraint']}", src=src)
            out["offers"] += 1
        elif reason:
            store.log(db, "check", "reject", uid, cid, reason=reason, src=src)
            out["rejected"].append(reason)
        if reason:
            if op["op"] == "update" and target is not None and not blocked:
                # The stored value is out of date and its replacement may not be kept.
                # A stale fact is worse than none, so the old one goes too.
                store.delete_memory(db, target, reason="superseded")
                gone.add(target["id"])
                current.pop(target["id"], None)
                store.log(db, "store", "delete", uid, cid, target["id"], reason="superseded")
                out["deleted"] += 1
            continue

        level = op["constraint"] if op["sens"] in ("H", "M", "R") else "none"
        rec = {"text": op["text"].strip(), "hint": op["hint"].strip(), "kind": op["kind"], "sens": op["sens"],
               "explicit": op["explicit"], "expires": op["expires"], "level": level,
               "sources": [_ref(conv, i) for i in op["src"]]}
        vector = embed.one(embed.memory_text(rec["text"], rec["hint"]))

        if op["op"] == "update" and target is not None:
            store.overwrite_memory(db, target, rec, conv["started_at"], vector)
            current[target["id"]] = rec["text"]
            store.log(db, "store", "update", uid, cid, target["id"], src=src)
            out["updated"] += 1
            continue

        if current:
            texts = embed.many(list(current.values()))
            if float(np.max(texts @ embed.one(rec["text"]))) >= config.DUP_THRESHOLD:
                store.log(db, "check", "reject", uid, cid, reason="duplicate", src=src)
                out["rejected"].append("duplicate")
                continue
        memory_id = store.insert_memory(db, uid, rec, conv["started_at"], vector)
        current[memory_id] = rec["text"]
        store.log(db, "store", "add", uid, cid, memory_id, src=src)
        out["added"] += 1

    if not consent:
        store.mark_conversation(db, conv, "done")
    db.commit()
    return out


def answer_offer(db, user_id, offer_id, yes, conv=None):
    """The user answers a consent offer. Returns None if there is no such offer.

    No:  nothing was stored and nothing is; the messages are excluded so it is not asked again.
    Yes: the conversation is read once more and only the agreed fact is stored. `conv` is the
         conversation the offer points at, supplied by whatever holds the chat history.
    """
    offer = store.get_pending(db, user_id, offer_id)
    if offer is None:
        return None
    cid = offer["conversation_id"]
    if not yes:
        for i in offer["messages"]:
            store.exclude(db, user_id, cid, i, "declined")
        store.delete_pending(db, offer_id)
        store.log(db, "consent", "declined", user_id, cid, reason=f"{offer['sens']}_{offer['level']}")
        db.commit()
        return {"status": "declined", "added": 0, "updated": 0}
    r = process(db, conv, consent=offer)
    if r["status"] == "failed":      # the offer stays open, so the answer can be given again
        return r
    store.delete_pending(db, offer_id)
    store.log(db, "consent", "granted", user_id, cid, reason=f"{offer['sens']}_{offer['level']}")
    db.commit()
    return r


def delete_by_id(db, user_id, memory_id):
    """The user deletes one memory from the list."""
    memory = store.get_memory(db, user_id, memory_id)
    if memory is None:
        return False
    store.delete_memory(db, memory)
    store.log(db, "forget", "delete", user_id, memory_id=memory_id, reason="by_id")
    db.commit()
    return True
