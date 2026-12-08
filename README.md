# Memory layer for a chat assistant

A memory layer that learns facts and preferences about a user
from their conversations, uses them in later conversations, lets the user see and delete
them, and updates them when the user changes something.

> **Status: in progress.** All four features run end to end and are scored (baseline
> below). Fixing the failures is next. This README is rewritten at submission.

## What it will do

1. **Learn:** extract memories from each conversation after it ends.
2. **Use:** retrieve the relevant ones when the same user starts a new conversation.
3. **See and delete:** list memories, delete by ID, or say "forget that" in chat.
4. **Update:** a changed fact replaces the old one.

## How I prioritised

The assignment lists nine stakeholder asks that conflict. The full reasoning, with the
test for each, is in [docs/decisions.md](docs/decisions.md). In short:

| Ask | What I did |
|---|---|
| Remember everything, forever | Partly. Durable facts and preferences only; dated facts expire. |
| Nothing sensitive stored | Mostly. Health, money and religion are stored only with the user's say: when they ask, or when they answer yes to a question raised after the conversation. Anything about children is never stored. |
| Use my diabetes in advice | Yes, because that user asked for it to be remembered. A health fact that advice must respect (an allergy, a medication) said without an ask is not dropped: the user is asked, and on a yes it is applied to every message. |
| Forget means gone everywhere, straight away | Yes. Hard delete during the chat turn; logs hold IDs, not text. |
| Never creepy | Yes. Personal facts are used only when relevant to the current message. |
| Phone and laptop | By design: memory is stored per user, not per device. Not demonstrated. |
| Under $0.02 per user per month | Designed for and measured, not optimised. |
| At most 300 ms added to a reply | Yes. No LLM call on the read path. |
| Ship by tomorrow | Scope cuts, listed below. |

The one place I knowingly depart from a stakeholder is Legal: storing a health fact on
explicit request is not "nothing sensitive gets stored". In a real product that needs
Legal's sign-off; here it is a single policy setting that can be switched off.

## What I cut

- A chat interface, deployment and authentication.
- Deleting the original chat transcripts (they are the input, not my store).
- Encryption at rest and audit logs.
- Cost and latency tuning.
- LiteLLM for model routing: it was compromised on PyPI twice in 2026, and two providers
  need only a small wrapper.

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

## Results

The synthetic set is held out: it was written before the system existed and nothing is
tuned on its conversations. It was run blind twice, at baseline and after the fixes.
That second run exposed a regression, which was fixed; the last column is the re-run
after that fix, so it is a regression check and not a blind score. The given set is
the tuning set; extraction is not deterministic, so its final column is three runs.
Reports are in [eval/reports](eval/reports).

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
the held-out set: recall held, the amount of extra material stored went up, and one
sensitive topic reached a hint. What went wrong, what was fixed and what was not is in
sections 11 and 12 of [docs/decisions.md](docs/decisions.md). Cost per user per month
and latency over repeated rounds are written in the last stage.
