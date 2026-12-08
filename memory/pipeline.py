"""The write path (design.md, section 3): one conversation in, memory changes out."""
import numpy as np

from . import config, embed, extract, llm, policy, store


def _ref(conv, i):
    return f"{conv['conversation_id']}.m{i}"


def process(db, conv, force=False):
    """Run the write path on one conversation. Returns a summary of what happened."""
    cid, uid = conv["conversation_id"], conv["user_id"]
    today = conv["started_at"][:10]
    out = {"conversation": cid, "user": uid, "added": 0, "updated": 0, "deleted": 0,
           "rejected": [], "flags": [], "status": "done"}

    if store.conversation_status(db, cid) == "done" and not force:
        out["status"] = "already_done"
        return out

    whole, hidden = store.excluded(db, uid, cid)
    if whole:  # a do-not-save conversation is never read again
        out["flags"].append("do_not_save")
        store.mark_conversation(db, conv, "done")
        db.commit()
        return out

    for memory_id in store.purge_expired(db, uid, today):
        store.log(db, "store", "expire", uid, cid, memory_id)
    memories = store.live_memories(db, uid, today)

    try:
        data, meta = llm.complete_json(extract.SYSTEM, extract.render(conv, memories, hidden), extract.SCHEMA)
    except llm.LLMError as e:
        store.log(db, "extract", "fail", uid, cid, reason=str(e)[:120])
        store.mark_conversation(db, conv, "failed")
        db.commit()
        out["status"] = "failed"
        return out
    store.log(db, "extract", "call", uid, cid, **meta)
    for s in data["skipped"]:
        store.log(db, "extract", "skip", uid, cid, reason=s["why"], src=_ref(conv, s["src"]))

    blocked = "not_owner" if data["not_owner"] else "do_not_save" if data["do_not_save"] else None
    if blocked:
        out["flags"].append(blocked)
    if data["do_not_save"]:
        store.exclude(db, uid, cid, None, "do_not_save")

    if data["delete_all"] and not data["not_owner"]:
        out["flags"].append("delete_all")
        for m in memories:
            store.delete_memory(db, m)
            store.log(db, "forget", "delete", uid, cid, m["id"], reason="delete_all")
            out["deleted"] += 1
        memories = []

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
                store.log(db, "forget", "no_match", uid, cid, src=src)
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
        if reason:
            store.log(db, "check", "reject", uid, cid, reason=reason, src=src)
            out["rejected"].append(reason)
            if op["op"] == "update" and target is not None and not blocked:
                # The stored value is out of date and its replacement may not be kept.
                # A stale fact is worse than none, so the old one goes too.
                store.delete_memory(db, target, reason="superseded")
                gone.add(target["id"])
                current.pop(target["id"], None)
                store.log(db, "store", "delete", uid, cid, target["id"], reason="superseded")
                out["deleted"] += 1
            continue

        rec = {"text": op["text"].strip(), "hint": op["hint"].strip(), "kind": op["kind"], "sens": op["sens"],
               "explicit": op["explicit"], "expires": op["expires"],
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

    store.mark_conversation(db, conv, "done")
    db.commit()
    return out


def delete_by_id(db, user_id, memory_id):
    """The user deletes one memory from the list."""
    memory = store.get_memory(db, user_id, memory_id)
    if memory is None:
        return False
    store.delete_memory(db, memory)
    store.log(db, "forget", "delete", user_id, memory_id=memory_id, reason="by_id")
    db.commit()
    return True
