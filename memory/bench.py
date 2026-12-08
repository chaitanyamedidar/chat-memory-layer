"""Read-path latency, measured over repeated rounds (design.md, section 4; the 300 ms ask).

One timing is not a measurement: the same code read 5 ms on an idle machine and 35 ms on
a busy one. This runs every probe message of the labels many times against a stored run,
then repeats the measurement for users with far more memories than the test data has.
"""
import random
import statistics
import tempfile
import time
from datetime import date
from pathlib import Path

import yaml

from . import embed, retrieve, store

WORDS = ("garden running piano kitchen travel budget project deadline family city bakery laptop "
         "novel exam training recipe meeting holiday language guitar cycling photography").split()


def _stats(ms):
    ms = sorted(ms)
    pick = lambda q: ms[min(len(ms) - 1, int(q * len(ms)))]
    return f"median {statistics.median(ms):.1f} ms, p95 {pick(0.95):.1f} ms, p99 {pick(0.99):.1f} ms, max {ms[-1]:.1f} ms"


def run(db_path, labels_path, rounds):
    start = time.perf_counter()
    embed.one("warm up")
    print(f"cold start, loading the embedding model once per process: {(time.perf_counter() - start) * 1000:.0f} ms")

    labels = yaml.safe_load(open(labels_path, encoding="utf-8"))
    db = store.connect(db_path)
    today = date.today().isoformat()
    probes = [(uid, p["msg"]) for uid, u in labels["users"].items() for p in u["probes"]]
    sizes = [len(store.live_memories(db, uid, today)) for uid in labels["users"]]
    times = [retrieve.retrieve(db, uid, msg, today, log=False)["latency_ms"]
             for _ in range(rounds) for uid, msg in probes]
    print(f"{len(probes)} probe messages x {rounds} rounds = {len(times)} calls, "
          f"{min(sizes)} to {max(sizes)} memories per user: {_stats(times)}")
    db.close()

    # The same read path for a user with many more memories than the test data has.
    rng = random.Random(0)
    with tempfile.TemporaryDirectory() as tmp:
        big = store.connect(Path(tmp) / "big.db")
        for n in (50, 200, 1000):
            uid = f"big{n}"
            texts = [f"Is interested in {' and '.join(rng.sample(WORDS, 3))}, case {i}" for i in range(n)]
            for text, vec in zip(texts, embed.many(texts)):
                store.insert_memory(big, uid, {"text": text, "hint": ", ".join(rng.sample(WORDS, 5)), "kind": "FACT",
                                               "sens": "0", "explicit": False, "expires": "", "sources": []},
                                    "2026-01-01T00:00:00+00:00", vec)
            big.commit()
            times = [retrieve.retrieve(big, uid, msg, today, log=False)["latency_ms"]
                     for _ in range(3) for _, msg in probes]
            print(f"one user with {n} memories, {len(times)} calls: {_stats(times)}")
        big.close()
