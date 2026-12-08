"""SQLite storage: memories, exclusions, the trace, and processed conversations.

A memory's text lives in exactly one row, with its embedding beside it. The
other tables hold IDs and message references only, never text.
"""
import json
import sqlite3
import uuid
from datetime import datetime, timezone

import numpy as np

SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL,
    text        TEXT NOT NULL,
    hint        TEXT NOT NULL,
    kind        TEXT NOT NULL,
    sens        TEXT NOT NULL,
    explicit    INTEGER NOT NULL,
    expires_at  TEXT,
    sources     TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL,
    embedding   BLOB NOT NULL,
    level       TEXT NOT NULL DEFAULT 'none'   -- none, soft or hard (extract.py: constraint)
);
CREATE INDEX IF NOT EXISTS memories_user ON memories(user_id);

CREATE TABLE IF NOT EXISTS exclusions (
    user_id         TEXT NOT NULL,
    conversation_id TEXT NOT NULL,
    message         INTEGER,            -- NULL means the whole conversation
    reason          TEXT NOT NULL,
    UNIQUE(user_id, conversation_id, message)
);

-- A consent offer waiting for the user's answer. It points at the user's own message
-- and holds no text: the sensitive fact is not stored anywhere until they say yes.
CREATE TABLE IF NOT EXISTS pending (
    id              TEXT PRIMARY KEY,
    user_id         TEXT NOT NULL,
    conversation_id TEXT NOT NULL,
    messages        TEXT NOT NULL,      -- JSON list of message numbers
    sens            TEXT NOT NULL,
    level           TEXT NOT NULL,
    created_at      TEXT NOT NULL,
    expires_at      TEXT NOT NULL,
    UNIQUE(user_id, conversation_id, messages, sens)
);

CREATE TABLE IF NOT EXISTS conversations (
    conversation_id TEXT PRIMARY KEY,
    user_id         TEXT NOT NULL,
    started_at      TEXT NOT NULL,
    status          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    ts              TEXT NOT NULL,
    user_id         TEXT,
    conversation_id TEXT,
    stage           TEXT NOT NULL,
    action          TEXT NOT NULL,
    memory_id       TEXT,
    reason          TEXT,
    src             TEXT,
    score           REAL,
    latency_ms      REAL,
    model           TEXT,
    tokens_in       INTEGER,
    tokens_out      INTEGER
);
"""


def connect(path):
    db = sqlite3.connect(str(path))
    db.row_factory = sqlite3.Row
    # Overwrite freed pages with zeros: without this, deleted text stays in the file.
    db.execute("PRAGMA secure_delete = ON")
    db.executescript(SCHEMA)
    if "level" not in {r["name"] for r in db.execute("PRAGMA table_info(memories)")}:   # older file
        db.execute("ALTER TABLE memories ADD COLUMN level TEXT NOT NULL DEFAULT 'none'")
    return db


def _row(r):
    m = dict(r)
    m["sources"] = json.loads(m["sources"])
    m["embedding"] = np.frombuffer(m["embedding"], dtype=np.float32)
    return m


def live_memories(db, user_id, today):
    """Memories of a user that have not expired on `today` (YYYY-MM-DD)."""
    rows = db.execute(
        "SELECT * FROM memories WHERE user_id = ? AND (expires_at IS NULL OR expires_at >= ?) "
        "ORDER BY created_at, id",
        (user_id, today),
    ).fetchall()
    return [_row(r) for r in rows]


def get_memory(db, user_id, memory_id):
    r = db.execute("SELECT * FROM memories WHERE user_id = ? AND id = ?", (user_id, memory_id)).fetchone()
    return _row(r) if r else None


def insert_memory(db, user_id, rec, when, embedding):
    memory_id = "m_" + uuid.uuid4().hex[:8]
    db.execute(
        "INSERT INTO memories (id, user_id, text, hint, kind, sens, explicit, expires_at, sources, "
        "created_at, updated_at, embedding, level) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (memory_id, user_id, rec["text"], rec["hint"], rec["kind"], rec["sens"], int(rec["explicit"]),
         rec["expires"] or None, json.dumps(rec["sources"]), when, when,
         np.asarray(embedding, dtype=np.float32).tobytes(), rec.get("level", "none")),
    )
    return memory_id


def overwrite_memory(db, memory, rec, when, embedding):
    """An update replaces the row's content. The old value is kept nowhere."""
    sources = memory["sources"] + [s for s in rec["sources"] if s not in memory["sources"]]
    db.execute(
        "UPDATE memories SET text=?, hint=?, kind=?, sens=?, explicit=?, expires_at=?, sources=?, "
        "updated_at=?, embedding=?, level=? WHERE id=?",
        (rec["text"], rec["hint"], rec["kind"], rec["sens"], int(rec["explicit"]), rec["expires"] or None,
         json.dumps(sources), when, np.asarray(embedding, dtype=np.float32).tobytes(),
         rec.get("level", "none"), memory["id"]),
    )


def delete_memory(db, memory, reason="forget"):
    """Hard delete, and exclude the messages the memory came from."""
    db.execute("DELETE FROM memories WHERE id = ?", (memory["id"],))
    for ref in memory["sources"]:
        conv, _, msg = ref.rpartition(".m")
        exclude(db, memory["user_id"], conv, int(msg), reason)


def purge_expired(db, user_id, today):
    rows = db.execute(
        "SELECT id FROM memories WHERE user_id = ? AND expires_at IS NOT NULL AND expires_at < ?",
        (user_id, today),
    ).fetchall()
    db.execute("DELETE FROM memories WHERE user_id = ? AND expires_at IS NOT NULL AND expires_at < ?",
               (user_id, today))
    return [r["id"] for r in rows]


def _offer(r):
    o = dict(r)
    o["messages"] = json.loads(o["messages"])
    return o


def add_pending(db, user_id, conversation_id, messages, sens, level, today, expires):
    db.execute("INSERT OR IGNORE INTO pending VALUES (?,?,?,?,?,?,?,?)",
               ("o_" + uuid.uuid4().hex[:8], user_id, conversation_id, json.dumps(sorted(messages)),
                sens, level, today, expires))


def pending_for(db, user_id, today):
    """Open offers of a user, the hard ones first."""
    rows = db.execute("SELECT * FROM pending WHERE user_id = ? AND expires_at >= ? "
                      "ORDER BY level = 'hard' DESC, created_at, id", (user_id, today)).fetchall()
    return [_offer(r) for r in rows]


def pending_in(db, conversation_id):
    return [_offer(r) for r in db.execute("SELECT * FROM pending WHERE conversation_id = ?", (conversation_id,))]


def get_pending(db, user_id, offer_id):
    r = db.execute("SELECT * FROM pending WHERE user_id = ? AND id = ?", (user_id, offer_id)).fetchone()
    return _offer(r) if r else None


def delete_pending(db, offer_id):
    db.execute("DELETE FROM pending WHERE id = ?", (offer_id,))


def clear_pending(db, user_id):
    return db.execute("DELETE FROM pending WHERE user_id = ?", (user_id,)).rowcount


def purge_pending(db, user_id, today):
    db.execute("DELETE FROM pending WHERE user_id = ? AND expires_at < ?", (user_id, today))


def exclude(db, user_id, conversation_id, message, reason):
    db.execute("INSERT OR IGNORE INTO exclusions VALUES (?,?,?,?)", (user_id, conversation_id, message, reason))


def excluded(db, user_id, conversation_id):
    """Returns (whole_conversation, set_of_message_numbers)."""
    rows = db.execute(
        "SELECT message FROM exclusions WHERE user_id = ? AND conversation_id = ?",
        (user_id, conversation_id),
    ).fetchall()
    return any(r["message"] is None for r in rows), {r["message"] for r in rows if r["message"] is not None}


def conversation_status(db, conversation_id):
    r = db.execute("SELECT status FROM conversations WHERE conversation_id = ?", (conversation_id,)).fetchone()
    return r["status"] if r else None


def mark_conversation(db, conv, status):
    db.execute("INSERT OR REPLACE INTO conversations VALUES (?,?,?,?)",
               (conv["conversation_id"], conv["user_id"], conv["started_at"], status))


def log(db, stage, action, user_id=None, conversation_id=None, memory_id=None, reason=None, src=None,
        score=None, latency_ms=None, model=None, tokens_in=None, tokens_out=None):
    """One trace row. IDs, codes and numbers only: never memory or message text."""
    db.execute(
        "INSERT INTO events (ts,user_id,conversation_id,stage,action,memory_id,reason,src,score,"
        "latency_ms,model,tokens_in,tokens_out) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (datetime.now(timezone.utc).isoformat(timespec="seconds"), user_id, conversation_id, stage, action,
         memory_id, reason, src, score, latency_ms, model, tokens_in, tokens_out),
    )
