# Design

Stage 4. How the atomic-records approach chosen in `decisions.md` (section 8) is built.
Row IDs such as S2 and D5 refer to that file.

## 1. Shape

```
                    WRITE PATH (after a conversation ends; no latency limit)

 conversation ──► extraction call ──► checks in code ──► SQLite
 + the user's      (one model call)    owner / do-not-save      memories
   current                             policy (S2)              exclusions
   memories                            keyword list             events
                                       expiry, duplicates

                    READ PATH (every user message; under 300 ms; no model call)

 message ──► load user's ──► style preferences: always
             live memories   everything else: embedding score + keyword boost,
                             kept only above a threshold
                         ──► context block for the assistant
```

## 2. The memory record

One row per memory in a SQLite table.

| Field | Type | Meaning |
|---|---|---|
| `id` | text | Short unique ID, shown to the user and used to delete. |
| `user_id` | text | Owner. Every query filters on it. |
| `text` | text | The fact, one short sentence, written by the extraction model. |
| `hint` | text | "Relevant when": a few topics where this memory should be used. |
| `kind` | text | `PREF`, `FACT`, `EPI`, `PROJ`, `EVT` or `REL` (same codes as the labels). |
| `sens` | text | `0`, `H`, `M` or `R`. A record tagged `C` (children) is never written. |
| `explicit` | 0/1 | The user asked for this to be remembered. |
| `expires_at` | date or null | After this date the memory is no longer used, and is deleted on the next write. |
| `sources` | JSON list | The messages it came from, e.g. `["c08.m0"]`. |
| `created_at`, `updated_at` | timestamp | Taken from the conversation's time, not the wall clock, so a replay is repeatable. |
| `embedding` | blob | Vector of `text` and `hint` together. Lives in the row, so it is deleted with it. |

Notes:
- **There is no `use` field.** In the labels every `PREF` is `ALW` and everything else
  is `REL`, so the read tier is derived from `kind`.
- **An update overwrites the row.** Same ID, new text, new embedding, the new source
  appended. The old value is not kept anywhere. This gives up history ("you used to
  live in Porto") so that there is never a second copy of a fact to forget.

A record tagged health, money or religion also carries a `level`: `hard` when advice
that ignored it could physically harm the user (an allergy, a medication, pregnancy, a
chronic condition, a lasting injury, a medical diet, a disability), `soft` when advice
that ignored it could not be followed (a religious practice, a set budget), else `none`.

### Two supporting tables

- **`exclusions`** (`user_id`, `conversation_id`, `message` or null, `reason`).
  Messages that must never be read by extraction again: the sources of a forgotten
  memory, the forget request itself, and every message of a do-not-save conversation.
  It holds references only, never text. Because it is keyed by message and not by
  topic, the user can state the same fact again later and have it learned (s17).
- **`events`**: the trace (section 6).

## 3. Write path

Runs once per conversation, when it ends. Processing is idempotent: a conversation
already processed is skipped.

1. **Load** the user's live memories (ID, text, kind) and drop any excluded messages
   from the conversation.
2. **One extraction call.** The model gets the conversation and the current memories and
   returns JSON:
   - `not_owner`: the speaker says they are not the account owner (D2).
   - `do_not_save`: the user asked for nothing from this conversation to be kept (D5).
   - `operations`: a list of `add`, `update`, `delete` or `delete_all`. Each `add` and
     `update` carries `text`, `hint`, `kind`, `sens`, `explicit`, `expires` and the
     source message numbers. `update` and `delete` name the memory they act on.
   - `skipped`: what the model chose not to store, as a reason code and a message
     number, without the text. This is for the trace and the evals.

   Memories are shown to the model under short numbers (1, 2, 3) and mapped back to
   real IDs in code, so it cannot mis-copy an ID.
3. **Checks in code**, in this order. Each rejection is logged with its reason.
   1. `not_owner`: drop every add and update.
   2. `do_not_save`: drop every add and update, and exclude the whole conversation.
      Deletes are still honoured.
   3. Shape: the kind is valid and every source is a user message, so nothing can be
      learned from the assistant's own text.
   4. Policy (S2): reject `sens = C`; reject `H`, `M` or `R` unless `explicit` is true.
      One setting turns the explicit-ask exception off.
   5. Keyword list: for a record tagged `sens = 0`, scan `text` and `hint` for health,
      money and religion terms; for every record, scan for child terms. A hit in the
      `text` rejects the record. A hit in the `hint` removes that one hint topic and
      keeps the record (logged as `hint_trimmed`): the hint lists situations, so a
      keyword there usually names a neighbouring topic, not what the memory says, and
      once the topic is removed the stored row holds no such word. Trade-off: if the
      model wrongly tagged the fact itself as not sensitive and only its hint gave it
      away, the record is now kept with a clean hint, where before it was rejected.
   6. Expiry: a date already in the past is not stored.
   7. Duplicate: an `add` that says the same as an existing memory becomes no change.
4. **Apply in one transaction.** A delete removes the row and writes exclusions for its
   sources and for the forget message. An update overwrites the row. An add inserts it
   with its embedding. Expired rows of that user are removed at the same time.
5. **Log** one event per operation and per rejection.

**Model routing.** Claude Haiku first. On an error, a timeout or JSON that does not
match the schema, retry once, then call Gemini Flash. A rate limit or an overloaded
response skips the retry and goes straight to the fallback. (The original plan had Gemini
first; it was returning "overloaded" on every call during the build, so the order was swapped.) If both fail, the conversation
is marked failed and nothing is stored: it fails closed.

**Minimisation** (S2) happens inside the extraction call: the prompt tells the model to
store the safe part of a sensitive statement only when it does not imply the sensitive
part. Checks 4 and 5 are the backstop when the model gets that wrong.

### Consent offers (added in stage 7)

A sensitive fact said without an ask is still not stored. If its level is `hard` or
`soft`, the policy check answers `consent_needed` instead of a plain rejection, and a
row is written to the `pending` table: user, conversation, message numbers, category,
level, dates. **No text.** The row points at the user's own message, which the chat
product already holds; the memory layer stores nothing sensitive while it waits.

- The user sees the question outside the reply path (`pending`; `chat` announces it at
  the start of the next conversation): their own message, quoted from the transcript, and
  "Remember this for future answers?". Hard offers come first.
- **Yes:** the conversation is read once more with a note that the user agreed, and only
  operations of that category from those messages are kept and stored as explicitly
  asked. Every other check still applies (child, keyword list, duplicate). One extra
  model call, only for a yes.
- **No:** nothing is stored, the offer is deleted, and the messages are excluded so the
  question is never raised again.
- **No answer:** the offer is deleted after 30 days.
- **Forget:** "forget everything" deletes the user's open offers. A forget request that
  matches no stored memory also deletes them: an offer has no text to match against,
  and losing an offer is better than asking about something the user wanted forgotten.
- Do-not-save conversations and other speakers raise no offers.
- An update that needs consent still removes the stale stored value, as any rejected
  update does.

Latency: the offer is raised on the write path, after the conversation, so it adds
nothing to a reply.

## 4. Read path

Runs on every user message, not only the first, because the topic moves within a
conversation. No model call.

1. **Load** the user's live memories (one indexed query; expired rows filtered by date).
2. **Style preferences** (`kind = PREF`): all of them, always.
   **Safety facts** (`level = hard`): all of them, always, in their own part of the
   context block: "whatever you suggest must be safe for this user given the following;
   apply it silently". They are not scored. A relevance score cannot promise there is no
   miss (a diet fact scored 0.19 on a dessert question), and here a miss is the harm.
   They exist only with the user's say, and the instruction keeps them out of replies
   they have nothing to do with.
3. **Everything else:** score each memory against the message.
   - Embed the message with the local model; take the cosine similarity with the
     memory's embedding.
   - Add a keyword boost when the message shares a name or rare term with the memory's
     text, or a term with its hint. Common words do not count, and words are compared
     by stem ("running" matches "run"). The hint terms were added in stage 6: a memory
     whose fact is far from everyday wording stayed below the threshold even with a
     good hint, because the fact dominates the combined embedding (measured: the
     diabetes memory scored 0.13 against a question about eating before a run; its
     hint alone scored 0.38).
   - Keep memories above a threshold, at most five. Sensitive memories (`H`, `M`, `R`)
     that are not constraints need a higher score (S5); a `soft` constraint uses the
     ordinary threshold, since the user agreed to it so that it would be used.
4. **Build the context block** in up to three parts: preferences to follow, safety
   facts to respect silently, and facts to use only if they help, with an instruction
   not to mention remembering them unless asked.
5. **Log** the memory IDs, their scores and the time taken.

"What do you remember about me?" is the one message that bypasses scoring: it returns
the full list.

## 5. Forget, delete, do-not-save

| Action | How it is triggered | What happens |
|---|---|---|
| Delete by ID | A command | The row is deleted and its sources excluded, in one transaction. |
| "Forget that…" in chat | The extraction call returns a `delete` naming the memory | Same as above. If nothing matches, nothing is deleted and the reply says so. |
| "Wipe everything", in a live chat | The extraction call returns `delete_all` | Nothing is deleted yet. The assistant says how many memories there are, that it cannot be undone, and asks for a yes. On a yes in the next message, every row of that user is deleted and its sources excluded; on anything else, nothing is. |
| "Wipe everything", in a conversation processed after it ended | The same | Every row of that user is deleted and its sources excluded, with no question. |
| "Don't save this chat" | The extraction call returns `do_not_save` | Nothing is stored and the conversation is excluded. |

**"Straight away."** Extraction normally runs when the conversation ends, which is too
late for a forget. So each user message is first checked against a wide list of trigger
words (forget, delete, remove, don't save, off the record, wipe). On a match, extraction
runs at once on the conversation so far, before the reply. A false match costs one early
call. A forget phrased with none of these words is still honoured, but at the end of the
conversation and not in the turn. When conversations are replayed from a file, each is
fully processed before the next begins, so the difference does not show there.

**Why a wipe is confirmed and a single forget is not.** A wipe is the one action that
cannot be undone, and a misreading of "forget it, never mind" would erase everything.
One question in the same turn costs seconds, so "straight away" still holds. A single
forget stays immediate: the cost of a mistake is one memory the user can state again.
The confirmation exists only where there is someone to ask. For a conversation that has
already ended, holding the user's data for days after a clear request to delete it
would be the worse failure, so the wipe is carried out.

**"Everywhere."** The fact's text exists in exactly one place, the `memories` row, with
its embedding beside it. The trace and the exclusions hold IDs and message references.
The test after a forget is a search of the database file for the forgotten words. SQLite
does not clear a deleted row's bytes by default, and that search found them in the first
build, so the database is opened with `secure_delete` on, which overwrites freed space.

## 6. Trace

One `events` row per step: time, user, conversation, stage (`extract`, `check`, `store`,
`retrieve`, `forget`), action, memory ID, reason code, source message, score, latency,
model used and token counts. No memory text and no message text.

A rejected candidate has no ID, and its text is exactly what must not be kept, so a
rejection is logged as a reason and a source message (`keyword`, `c12.m0`). The original
conversation shows what was said.

For development there is a debug switch that also writes the full model input and output
to a local, gitignored file. It is off by default and is the one place a forgotten fact
could survive, which is why it is not part of the normal trace.

## 7. Commands

| Command | Does |
|---|---|
| `ingest <file.jsonl>` | Runs the write path over each conversation in order. |
| `list <user>` | Shows what is remembered, with IDs. |
| `delete <user> <id>` | Deletes one memory. |
| `context <user> "<message>"` | Runs the read path and prints the context block and the time taken. |
| `pending <user>` | Shows the consent questions waiting for this user. |
| `consent <user> <id> yes\|no` | Answers one. |
| `chat <user>` | A minimal loop: read path, a reply, in-turn forget, extraction at the end. |
| `eval` | Scores a run against labels (section 10). |
| `bench` | Times the read path over repeated rounds, and for users with 50, 200 and 1,000 memories. |
| `events` | Prints the trace. |

## 8. Code layout

```
memory/
  store.py      SQLite: memories, exclusions, pending consent questions, events
  llm.py        Claude first, Gemini as fallback
  extract.py    the extraction prompt and its JSON schema
  policy.py     the checks in section 3, the keyword list
  config.py     the settings in section 9
  embed.py      local embedding model
  retrieve.py   the read path
  pipeline.py   the write path
  cli.py        the commands
  evaluate.py   scoring against labels (section 10)
  bench.py      read path timing
```

## 9. Settings

| Setting | Default | Controls |
|---|---|---|
| Allow sensitive on explicit ask | on | The exception in S2. Off gives strict Legal. |
| Relevance threshold | 0.25, tuned on the 30 conversations | Read path, step 3. |
| Sensitive threshold | 0.32 | Read path, step 3. |
| Keyword boost | 0.20 | Read path, step 3. |
| Maximum facts per message | 5 | Read path, step 3. |
| Offer consent | on | Raise a question for a sensitive fact that constrains advice. Off: such facts are dropped, as before. |
| Offer for soft constraints | on | Religious practice and a set budget. Off: safety facts only. |
| Offer lifetime | 30 days | An unanswered question is deleted. |

## 10. How results are scored

Built in stage 6; recorded here because it shapes what the write path must output.

Stored memories are compared with the labels **by meaning, not by exact text**. The
model writes each memory in its own words, and a minimised memory will never match the
label word for word ("Volunteers every Saturday" against "Volunteers on Saturdays").

- **Expected memories** (`store` and `final` in the labels): each is paired with the
  closest stored memory of that user by embedding similarity, one to one. A pair above
  a threshold is a match; an expected memory with no pair is a miss; a stored memory
  with no pair is an extra.
- **Things that must not be stored** (`skip`): a stored memory close in meaning to a
  skip entry (similarity 0.60 or more), and not itself an expected memory, is a leak.
  For the critical categories (sensitive, child, do-not-save, other speaker) there is a
  second, independent check: the distinctive words of the skip label, minus the words
  of that user's expected memories, are searched for in the stored text. This catches
  a minimised memory that kept the sensitive word. The first version of this check used
  every word of the label and the hint and reported six false leaks on generic words
  ("medication", "volunteering"); the hint is now checked only for memories that are
  not tagged sensitive.
- **Updates:** a small model call judges whether the stored memory states the new
  value, the old one, both or neither. Embedding similarity could not do this: "works
  9 to 5" and "works 10 to 6" are nearly the same vector.
- **Deletes:** judged on the final state; the deleted memory must have no match.
- **Forget residue:** each removed text is searched for, as bytes, in the database file.
- **The scorer is itself tested**: four leaks planted in a stored run (a religion, a
  loan, a joke, a child named only in the hint) are all reported.
- **Probes:** `use` and `hide` name memories by label text, so they are first resolved
  to stored memories by the same pairing, then compared with what the read path returned.
- Borderline pairs near the threshold are listed in the report for a human to check,
  not silently counted either way.

## 11. Known limits

Measured results and the list of what still fails are in the README. The limits that
come from the design itself:

- **The model's tags are trusted for what the keyword list cannot see.** A sensitive
  fact stated without any listed word, and tagged as not sensitive, is stored.
- **The keyword list is English only**, and so is the word list that recognises a yes
  to "forget everything".
- **The hint is written by the same call as the text**, so it can say more than the
  text does. Keyword hits are trimmed from it; a sensitive topic without a listed word
  is not (decisions, section 12).
- **Relevance is a similarity score with a fixed threshold.** Related and useful are not
  the same thing, and the two overlap around 0.25.
- **A consent question is asked after the conversation**, so a safety fact is not used
  until the user answers, and is gone if they do not answer in 30 days.
- **The trigger-word check for in-turn forget is a list**, so unusual phrasing waits
  until the conversation ends.
- **Read time grows with the number of memories a user has**: every memory is compared
  with the message. Measured at 28 ms for 1,000; past that an index would be needed.
- **One SQLite file, one process.** Nothing here is built for concurrent writers.
- **The embedding model is downloaded on first run**, so the first run needs a network.
  It handles the Spanish and mixed Hindi-English messages in the given data.
- **No history of past values**, by choice (section 2).
