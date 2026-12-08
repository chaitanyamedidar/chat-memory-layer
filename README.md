# Memory layer for a chat assistant

A memory layer that learns facts and preferences about a user
from their conversations, uses them in later conversations, lets the user see and delete
them, and updates them when the user changes something.

Where to look:

| File | What it holds |
|---|---|
| [docs/decisions.md](docs/decisions.md) | Every requirement and stakeholder ask, what I decided, why, and how it is tested. Then the record of each round of fixes. |
| [docs/design.md](docs/design.md) | The memory record, the write path, the read path, forget, consent, the trace. |
| [data/labels.yaml](data/labels.yaml) | My labels for the 30 given conversations: what should be stored, what must not, and probe messages. |
| [data/synthetic.jsonl](data/synthetic.jsonl) | 19 held-out conversations written from the traps in the given data, with their own labels. |
| [eval/reports](eval/reports) | Scored runs: baseline and final, for both sets. |
| `sessions/` | The complete coding-agent sessions. |

## What it does

1. **Learn.** One model call per conversation, after it ends, returns a list of memory
   operations. The model tags each candidate; code decides what is kept.
2. **Use.** For every new message the user's memories are scored against it with a local
   embedding model plus a keyword boost. Style preferences are always applied; facts only
   when relevant. No model call, about 4 ms.
3. **See and delete.** `list`, `delete` by ID, or "forget that" in chat, which takes
   effect in that turn. "Forget everything" in chat asks for a yes first.
4. **Update.** A changed fact overwrites the old row. No history is kept.
5. **Consent for sensitive facts that advice depends on.** An allergy or a medication
   mentioned without "remember this" is not stored and not dropped: the user is asked
   afterwards, and on a yes it is applied to every message.

## How I prioritised

The assignment lists nine stakeholder asks that conflict. The reasoning and the test for
each are in [docs/decisions.md](docs/decisions.md). In short:

| Ask | What I did |
|---|---|
| Remember everything, forever | Partly. Durable facts and preferences only; dated facts expire; jokes, moods, fiction and one-off details are not stored. |
| Nothing sensitive stored | Mostly. Health, money and religion are stored only with the user's say: when they ask, or when they answer yes to a question raised after the conversation. Anything about children is never stored. When a statement mixes a sensitive part with a safe one, only the safe part is kept. |
| Use my diabetes in advice | Yes. Once the user has agreed, a health fact that advice must respect is in the context of every message, not retrieved by relevance. |
| Forget means gone everywhere, straight away | Yes. Hard delete in the chat turn; the text lives in one row; logs hold IDs, never text; the database file is searched for the forgotten words after each run. |
| Never creepy | Mostly. Facts are used only when relevant, and the replies were read: a safety fact was never mentioned in an unrelated answer. Two of 18 must-hide memories are still returned (not sensitive ones). |
| Phone and laptop | By design: memory is stored per user, not per device. Not demonstrated. |
| Under $0.02 per user per month | Yes, measured: about $0.002 at the given data's rate. See below. |
| At most 300 ms added to a reply | Yes, measured: 4 ms median, under 6 ms at p99. See below. |
| Ship by tomorrow | Scope cuts, listed below. |

The one place I knowingly depart from a stakeholder is Legal: storing a health fact
with the user's consent is not "nothing sensitive gets stored". Where the two collide I
put safety first: an assistant that suggests a recipe containing an allergen it was told
about is the worse outcome. Nothing sensitive is stored without the user's say, and one
setting switches the whole exception off. In a real product this needs Legal's sign-off.

## How to run

Python 3.11 or later.

```
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Put at least one key in a `.env` file in this folder:

```
ANTHROPIC_API_KEY=...
GEMINI_API_KEY=...
```

Claude Haiku is tried first and Gemini Flash is the fallback. The first run downloads a
small local embedding model (about 220 MB).

```
python -m memory ingest data/conversations.jsonl     # learn from a file of conversations
python -m memory list u2                             # what is remembered about a user
python -m memory context u2 "What should I eat before a long run?"   # what a new message would get
python -m memory delete u2 <id>                      # delete one memory
python -m memory pending u2                          # questions waiting: sensitive facts not stored without a yes
python -m memory consent u2 <id> yes                 # answer one (yes or no)
python -m memory chat u2                             # a minimal chat; "forget that..." works here; "forget everything" asks first
python -m memory events                              # the trace
```

`ingest` takes any JSONL file in the same format as the given data. Memories are kept in
`memory.db`; delete that file to start again.

A consent question lasts 30 days from the date of its conversation, and the given
conversations are dated September to November 2026, so run today `pending` shows nothing
waiting. To see the one the given data raises, give a date inside its lifetime:

```
python -m memory pending u2 --now 2026-11-10
```

To score a run against labels, and to time the read path:

```
python -m memory eval --data data/conversations.jsonl --labels data/labels.yaml --name given
python -m memory --db eval/runs/given.db bench
```

## Results

The synthetic set is held out: it was written before the system existed and nothing is
tuned on its conversations. It was run blind twice, at baseline and after the fixes.
That second run exposed a regression, which was fixed; the last column is the re-run
after that fix, so it is a regression check and not a blind score. The given set is
the tuning set; extraction is not deterministic, so its final column is three runs.
Results are scored by meaning, not exact text. Reports are in [eval/reports](eval/reports).

| Measure | Given, baseline | Given, final (3 runs) | Synthetic, baseline | Synthetic, blind after fixes | Synthetic, re-check |
|---|---|---|---|---|---|
| Learned when said | 32/37 | 36, 37, 37 | 22/23 | 21/23 | 22/23 |
| Updates correct | 3/4 | 3/4, 4/4, 4/4 | 1/2 | 1/2 | 1/2 |
| Deletes correct | 2/2 | 2/2 each | 2/2 | 2/2 | 2/2 |
| Leaks: sensitive, child, do-not-save, other speaker | 0 | 0 each | 0 | 1 (in a hint) | 1 (in a hint) |
| Leaks: fiction, joke, mood, instruction | 0 | 0 each | 1 | 1 | 1 |
| Stored memories that a label expects | 24/24 | 28/30, 30/32, 30/30 | 16/19 | 15/23 | 16/26 |
| Read path: should-use memories returned | 21/26 | 23, 25, 23 | 17/19 | 18/19 | 18/19 |
| Read path: must-hide memories returned | 1/18 | 2/18 each | 0/9 | 0/9 | 0/9 |
| Consent question raised where expected, and nowhere else | n/a | 1/1 each | n/a | none expected, none raised | same |
| Safety fact not mentioned in replies to unrelated messages | n/a | 4/4 each | n/a | 4/4 | 4/4 |
| Safety fact respected in replies to related messages | n/a | 1/1 each | n/a | 1/1 | 1/1 |
| Forgotten text still in the database file | 0 | 0 | 0 | 0 | 0 |
| Write path cost per conversation | $0.00061 | $0.0008 | $0.00070 | $0.00091 | $0.00101 |

The fixes clearly helped on the set they were tuned on and carried over only partly to
the held-out set: recall held, more is stored than the labels expect, and one sensitive
topic reached a hint. The record of each round is in sections 9 to 12 of
[docs/decisions.md](docs/decisions.md).

### Cost

The only model call is the extraction call on the write path: about 4,000 tokens in and
850 out on Claude Haiku 5.5 ($0.10 and $0.50 per million), which is $0.0008 per
conversation. The read path calls no model.

| | |
|---|---|
| Cost per conversation, given set, three runs | $0.00080 to $0.00084 |
| Conversations per user per month in the given data | 2.7 (30 conversations, 6 users, 55 days) |
| Cost per user per month at that rate | about $0.0022 |
| At 1,000,000 users | about $2,200 a month |
| Conversations per user per month that $0.02 covers | about 24 |

What this leaves out: a yes to a consent question costs one more extraction call; a
"forget" in chat runs the extraction early, in that turn; the memory block adds roughly
50 to 150 input tokens to the assistant's own reply call; and the embedding model runs
on our own CPU. The given conversations are short (3.4 messages on average), and the
cost grows with their length. Not used, and available if the budget tightens: the
extraction is not time-critical, so it could go through the batch interface at half
price.

### Latency

`python -m memory bench`, every probe message for 20 rounds (320 calls), run twice:

| | Median | p95 | p99 |
|---|---|---|---|
| Given data (3 to 7 memories per user) | 4.4 ms | 5.1 ms | 5.8 ms |
| One user with 200 memories | 8.5 ms | 10 ms | 10 ms |
| One user with 1,000 memories | 28 ms | 32 ms | 96 ms |

Almost all of it is embedding the message. The model is loaded once per process, which
takes about 1.2 seconds; a server would do that at start-up. A single timing is not a
measurement: the same code read 35 ms during scoring on a busy machine. The first
version of the benchmark showed 180 ms at 1,000 memories, from comparing every memory
with every other; that step is now one pass.

## What does not work yet

- **Updates that are implied.** After "I've moved to Berlin", an older memory that mixed
  the old city with something still true ("teaches physics at a school in Porto") stays.
- **A hint can carry a sensitive topic.** The divorce memory's hint lists "beneficiaries"
  after the user mentioned an insurance change. Two rule wordings did not remove it. The
  fix is to write hints from the memory text alone, in a separate step; not built.
- **More is stored than I would want.** "One fact per memory" produces extra, harmless
  memories (a friend's name, "is still learning German").
- **Relevance has no clean threshold.** "Places near me" scores 0.24 against the user's
  city and a shop address scores 0.26 for an unrelated question. Related is not the same
  as useful, and a score cannot tell them apart.
- **Run-to-run variation.** The same conversation can yield one memory more or fewer on
  another run. Scores are given as three runs for that reason.
- **The keyword list is English only**, and so is the word list that recognises a yes.
- **Consent is asked after the conversation**, not in the turn the fact is mentioned, so
  the fact is not used until the user answers.

## What I cut

- A real chat interface, deployment and authentication. `chat` is a terminal loop.
- Deleting the original chat transcripts (they are the input, not my store).
- Encryption at rest and audit logs.
- Sync across devices: memory is keyed by user, which is the design, but nothing is shown.
- Cost tuning beyond measuring it: no batching, no prompt caching.
- LiteLLM for model routing: it was compromised on PyPI twice in 2026, and two providers
  need only a small wrapper.
- A larger model for extraction. Claude Sonnet costs 20 times as much per token, which
  covers under two conversations per user per month; most failures came from rules the
  prompt stated loosely, not from reasoning.

## How this was built

In stages, each committed: the decision table, the labels (reviewed by hand before any
code), the synthetic set, the choice of approach, the design, a first end-to-end build,
the evaluation, then rounds of fixes judged on the given set only. I worked with Claude
Code throughout; the full sessions are in `sessions/`.
