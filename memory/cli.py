"""Command line: ingest, list, delete, pending, consent, context, chat, eval, events."""
import argparse
import json
import os
import re
import sys
from datetime import date, datetime

from . import config, embed, llm, pipeline, retrieve, store

# A wide net on purpose: a false match only costs one early extraction call.
FORGET_TRIGGER = re.compile(
    r"\b(forget|delete|remove|erase|wipe|don'?t (save|store|keep|remember)|do not (save|store|keep|remember)"
    r"|off the record|stop remembering)\b",
    re.IGNORECASE,
)


CONFIRM = re.compile(r"^\W*(yes|yep|yeah|y|confirm|confirmed|do it|go ahead|sure|please do)\b", re.IGNORECASE)


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def cmd_ingest(db, args):
    for conv in read_jsonl(args.file):
        r = pipeline.process(db, conv, force=args.force)
        extra = " ".join(filter(None, [
            ",".join(r["flags"]),
            ("rejected: " + ",".join(r["rejected"])) if r["rejected"] else "",
            r["status"] if r["status"] != "done" else "",
        ]))
        print(f"{r['conversation']:>5} {r['user']:<4} +{r['added']} ~{r['updated']} -{r['deleted']}  {extra}")


def print_memories(memories):
    if not memories:
        print("(nothing remembered)")
        return
    for m in memories:
        tags = m["kind"] + (f" {m['sens']}" if m["sens"] != "0" else "")
        expiry = f"  (until {m['expires_at']})" if m["expires_at"] else ""
        print(f"{m['id']}  [{tags}]  {m['text']}{expiry}")
        if getattr(print_memories, "verbose", False):
            print(f"            hint: {m['hint']}   from: {', '.join(m['sources'])}")


def cmd_list(db, args):
    print_memories.verbose = args.verbose
    print_memories(store.live_memories(db, args.user, args.now))


def cmd_delete(db, args):
    ok = pipeline.delete_by_id(db, args.user, args.id)
    print("deleted" if ok else "no such memory for this user")


# Transcripts of `chat`. They stand in for the chat product's own history, which is where a
# consent offer points: the memory layer keeps the pointer, never the text.
CHATS = config.ROOT / "chats.jsonl"
CATEGORY = {"H": "health", "M": "money", "R": "religion"}


def find_conversation(conversation_id, args):
    paths = (args.data or []) + [str(config.ROOT / "data" / "conversations.jsonl"), str(CHATS)]
    for path in paths:
        if os.path.exists(path):
            for conv in read_jsonl(path):
                if conv["conversation_id"] == conversation_id:
                    return conv
    return None


def cmd_pending(db, args):
    offers = store.pending_for(db, args.user, args.now)
    if not offers:
        print("(no questions waiting)")
    for o in offers:
        conv = find_conversation(o["conversation_id"], args)
        quote = (" / ".join(conv["messages"][i]["content"] for i in o["messages"]) if conv
                 else "(conversation not found: pass --data <file>)")
        kind = "safety" if o["level"] == "hard" else "so advice fits you"
        print(f"{o['id']}  [{CATEGORY[o['sens']]}, {kind}]  On {o['created_at']} you wrote:")
        print(f'            "{quote}"')
        print(f"            Remember this for future answers?   memory consent {args.user} {o['id']} yes|no")


def cmd_consent(db, args):
    offer = store.get_pending(db, args.user, args.id)
    if offer is None:
        print("no such question for this user")
        return
    yes = args.answer == "yes"
    conv = find_conversation(offer["conversation_id"], args) if yes else None
    if yes and conv is None:
        print("conversation not found: pass --data <file>")
        return
    r = pipeline.answer_offer(db, args.user, args.id, yes, conv)
    if not yes:
        print("not stored; you will not be asked about this again")
    elif r["status"] == "failed":
        print("could not reach the model; the question is still open")
    elif r["added"] + r["updated"]:
        print(f"stored {r['added'] + r['updated']} memory(ies); see: memory list {args.user}")
    else:
        print("nothing could be stored" + (f" ({', '.join(r['rejected'])})" if r["rejected"] else ""))


def cmd_context(db, args):
    embed.one("warm up")  # load the model first, so the time shown is the read path itself
    r = retrieve.retrieve(db, args.user, args.message, args.now)
    print(r["block"] or "(no memory used)")
    print(f"\n[{r['latency_ms']:.1f} ms]")
    if args.verbose:
        for s in sorted(r["scored"], key=lambda s: -s["score"]):
            print(f"  {s['score']:.2f} (cos {s['cosine']:.2f} + {s['boost']:.2f})  {s['memory']['text']}")


def cmd_events(db, args):
    rows = db.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?", (args.n,)).fetchall()
    for r in reversed(rows):
        fields = [r["stage"], r["action"], r["user_id"], r["conversation_id"], r["memory_id"], r["reason"],
                  r["src"], f"score={r['score']}" if r["score"] is not None else None,
                  f"{r['latency_ms']}ms" if r["latency_ms"] is not None else None, r["model"],
                  f"in={r['tokens_in']} out={r['tokens_out']}" if r["tokens_in"] is not None else None]
        print("  ".join(str(f) for f in fields if f))


def cmd_eval(db, args):
    from . import evaluate
    evaluate.run(args.data, args.labels, args.name, reuse=args.reuse)


def cmd_chat(db, args):
    """A minimal chat to show the pieces working together. Type /quit to end."""
    now = datetime.now().astimezone()
    conv = {"conversation_id": "chat_" + now.strftime("%Y%m%d_%H%M%S"), "user_id": args.user,
            "started_at": now.isoformat(timespec="seconds"), "messages": []}
    today = now.date().isoformat()
    awaiting_wipe = False
    embed.one("warm up")  # load the model now, so the time shown per message is the read path itself
    print(f"Chatting as {args.user}. /quit to end, /list to see memories.")
    waiting = len(store.pending_for(db, args.user, today))
    if waiting:
        print(f"{waiting} question(s) waiting about what to remember: memory pending {args.user}")
    while True:
        try:
            message = input("\nyou> ").strip()
        except EOFError:
            break
        if message == "/quit":
            break
        if message == "/list":
            print_memories(store.live_memories(db, args.user, today))
            continue
        if not message:
            continue
        conv["messages"].append({"role": "user", "content": message})
        note = ""
        if awaiting_wipe:   # the previous turn asked them to confirm erasing everything
            awaiting_wipe = False
            if CONFIRM.search(message):
                n = pipeline.wipe(db, args.user, conv["conversation_id"])
                db.commit()
                note = (f"\nThe user confirmed. All {n} memories about them have just been erased. "
                        "Tell them plainly that it is done.")
            else:
                note = ("\nThe user did not confirm, so nothing was erased. Say so in a few words and "
                        "do not ask again.")
        elif FORGET_TRIGGER.search(message):  # honour a forget in the turn it is said
            # One memory is forgotten at once. Everything is the one request that cannot be
            # undone and that a misreading would turn into a disaster, so it is confirmed first.
            r = pipeline.process(db, conv, force=True, hold_wipe=True)
            count = len(store.live_memories(db, args.user, today))
            if "wipe_requested" in r["flags"] and count:
                awaiting_wipe = True
                note = (f"\nThe user asked to erase everything remembered about them ({count} memories). "
                        "Nothing has been erased yet. Ask them to confirm with a yes, and say it cannot "
                        "be undone. Do not say it has been done.")
            else:
                note = (f"\nMemory actions just taken for this message: {r['deleted']} memory(ies) deleted"
                        f"{', this conversation will not be saved' if 'do_not_save' in r['flags'] else ''}. "
                        "Tell the user plainly what was done; if nothing was deleted, say nothing matched.")
        ctx = retrieve.retrieve(db, args.user, message, today)
        system = "You are a helpful assistant.\n\n" + ctx["block"] + note
        reply = llm.complete_text(system, conv["messages"])
        conv["messages"].append({"role": "assistant", "content": reply})
        print(f"\nassistant> {reply}")
        print(f"   [memory: {len(ctx['prefs'])} preferences, {len(ctx['facts'])} facts, {ctx['latency_ms']:.0f} ms]")
    if conv["messages"]:
        with open(CHATS, "a", encoding="utf-8") as f:   # the transcript, so an offer can point at it
            f.write(json.dumps(conv, ensure_ascii=False) + "\n")
        r = pipeline.process(db, conv, force=True, hold_wipe=True)   # a wipe here was settled in its turn
        print(f"\n[conversation saved to memory: +{r['added']} ~{r['updated']} -{r['deleted']}]")
        if r["offers"]:
            print(f"[{r['offers']} question(s) for you about what to remember: memory pending {args.user}]")


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="memory", description="A memory layer for a chat assistant.")
    p.add_argument("--db", default=str(config.DB_PATH), help="SQLite file (default: memory.db)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("ingest", help="run the write path over a JSONL file of conversations")
    s.add_argument("file")
    s.add_argument("--force", action="store_true", help="re-process conversations already done")
    s.set_defaults(fn=cmd_ingest)

    s = sub.add_parser("list", help="show what is remembered about a user")
    s.add_argument("user")
    s.add_argument("--now", default=date.today().isoformat(), help="date used for expiry (YYYY-MM-DD)")
    s.add_argument("-v", "--verbose", action="store_true")
    s.set_defaults(fn=cmd_list)

    s = sub.add_parser("delete", help="delete one memory by ID")
    s.add_argument("user")
    s.add_argument("id")
    s.set_defaults(fn=cmd_delete)

    s = sub.add_parser("pending", help="questions waiting for the user: sensitive facts not stored without a yes")
    s.add_argument("user")
    s.add_argument("--now", default=date.today().isoformat())
    s.add_argument("--data", action="append", help="JSONL file holding the conversation (repeatable)")
    s.set_defaults(fn=cmd_pending)

    s = sub.add_parser("consent", help="answer one of those questions")
    s.add_argument("user")
    s.add_argument("id")
    s.add_argument("answer", choices=["yes", "no"])
    s.add_argument("--data", action="append", help="JSONL file holding the conversation (repeatable)")
    s.set_defaults(fn=cmd_consent)

    s = sub.add_parser("context", help="run the read path for one message")
    s.add_argument("user")
    s.add_argument("message")
    s.add_argument("--now", default=date.today().isoformat())
    s.add_argument("-v", "--verbose", action="store_true")
    s.set_defaults(fn=cmd_context)

    s = sub.add_parser("chat", help="a minimal chat that reads and writes memory")
    s.add_argument("user")
    s.set_defaults(fn=cmd_chat)

    s = sub.add_parser("eval", help="run the write path over a labelled file and score it")
    s.add_argument("--data", required=True)
    s.add_argument("--labels", required=True)
    s.add_argument("--name", required=True, help="names the run and its report")
    s.add_argument("--reuse", action="store_true", help="score the last run again without calling the model")
    s.set_defaults(fn=cmd_eval)

    s = sub.add_parser("bench", help="time the read path over repeated rounds (uses --db)")
    s.add_argument("--labels", default=str(config.ROOT / "data" / "labels.yaml"), help="labels file with probe messages")
    s.add_argument("--rounds", type=int, default=20)
    s.set_defaults(fn=lambda db, args: __import__("memory.bench", fromlist=["run"]).run(args.db, args.labels, args.rounds))

    s = sub.add_parser("events", help="show the most recent trace rows")
    s.add_argument("-n", type=int, default=40)
    s.set_defaults(fn=cmd_events)

    args = p.parse_args(argv)
    db = store.connect(args.db)
    try:
        args.fn(db, args)
    finally:
        db.close()
