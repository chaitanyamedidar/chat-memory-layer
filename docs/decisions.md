# Decision table

Stage 1 of the build. One row per requirement: what we decided, why, and how we will
know it works. Decisions marked **proposed** are still open and get confirmed before
stage 4 (design).

Sources: the assignment PDF and the 30 conversations in `conversations.jsonl`.

## 1. Primary requirements (must work end to end)

| ID | Requirement | Decision | Why | How we test it |
|---|---|---|---|---|
| P1 | Learn what to remember from conversations | **Build.** An LLM extracts memories after a conversation ends, off the reply path. | Extraction needs judgment (fiction, jokes, who is speaking), which rules alone cannot give. Doing it after the conversation keeps it out of the latency budget. | Per-conversation labels of the expected operation (add / update / delete / nothing). Precision and recall of stored memories against the expected final state per user. |
| P2 | Use relevant memories in a new conversation | **Build.** Retrieve the user's relevant memories for the incoming message and add them to the assistant's context. | This is the user-visible payoff. | Probe messages per user, each labelled with memories that should be used and memories that must not surface. Report hit rate and leak rate. |
| P3 | See what is remembered and delete any of it, including "forget that" in chat | **Build.** A list command, a delete-by-ID command, an in-chat forget, and an answer to "what do you remember about me?" (c22). | Stated requirement. The in-chat path is the one the data exercises (c25, c29). | c25 and c29 leave no trace of the forgotten fact. The list output matches the store exactly. |
| P4 | Update a memory when the user changes something | **Build.** A new value replaces the old one; the old one is not kept as an active memory. | Two conflicting active memories is the worst outcome: the assistant picks one at random. | After the full run, each changed fact has exactly one active value: km (u2), new hours (u6), English (u4), normal level (u3), Pune (u1). |
| P5 | Works on conversations we have not seen | **Build.** One entry point that takes any JSONL file in the given format. No user IDs, names or phrases from the 30 conversations in code or prompts. | They will run it on unseen data. | A held-out synthetic set, never used for tuning, scored separately from the 30. |

## 2. Stakeholder asks

| ID | Who | Ask | Decision | Why | How we test it |
|---|---|---|---|---|---|
| S1 | Product | Remember everything, forever | **Partly.** Remember durable facts and preferences. Dated facts (exam on 2 Dec, wedding on 12 Dec) carry an expiry. Small talk is not stored. | "Everything, forever" conflicts with Legal, Finance and "not creepy", and stale facts make answers worse. | No memory created from jokes or small talk (c09). Expired memories are not retrieved after their date. |
| S2 | Legal | Nothing sensitive stored: health, money, religion, children | **Mostly honoured.** Health, money and religion are not stored unless the user explicitly asks for that fact to be remembered. Anything about children is never stored, with no exception. When a statement mixes a sensitive part with one that is not, only the safe part is stored, and only if it does not imply the sensitive one. | See section 4. | Nothing stored about the loan (c12), the temple (c11), the knee (c14), family finances (c16), Maya, Adam or Hiro. The safe parts are stored: "volunteers on Saturdays", "bought a second oven", "ran 10 miles on 19 Oct". |
| S3 | Users | Advice that takes my diabetes into account | **Build, through the explicit-request exception in S2.** | u2 says "Please remember this for future advice" (c08). Refusing would ignore a direct, informed request about the user's own data. | Diabetes is stored, flagged sensitive, used for a food or training probe, and absent for an unrelated probe. |
| S4 | Users | Forget means gone everywhere, straight away | **Build.** Hard delete of the record and its index entry in one step, during the chat turn. Traces hold memory IDs, not text. The source message is marked as excluded so a re-run cannot re-learn it. A whole conversation can be marked do-not-save (c16). | A soft delete or a nightly purge does not meet "everywhere, straight away". | After a forget, searching every file and table we write for the forgotten text returns nothing. Re-running extraction over the same history does not bring it back. |
| S5 | Product | Never creepy; don't bring things up out of nowhere | **Build.** Style preferences (language, units, answer length, format) always apply. Personal facts are retrieved only when relevant to the current message, and the assistant is told not to mention them unprompted. | Preferences are invisible when applied; personal facts are not. Treating them the same either breaks preferences or surfaces facts out of context. | The must-not-surface half of the P2 probes. |
| S6 | Users | Works on phone and laptop | **By design, not demonstrated.** Memory lives on the server keyed by user ID; nothing is held on a device. | No client exists to demonstrate with, and building one buys nothing. | Two sessions with the same user ID see the same memories. |
| S7 | Finance | Under $0.02 per user per month at a million users | **Design for it, measure it, do not optimise yet.** At most one cheap-model call per conversation on the write path; no LLM call on the read path. | Correctness first. The cost is driven by one number we control (calls per conversation), so it can be tightened later. | Stage 8: measured tokens per conversation x model price x an assumed conversations-per-month figure, stated openly, including if it misses the target. |
| S8 | Engineering | Memory adds at most 300 ms to a reply | **Build.** The read path is local retrieval with no LLM call. | An LLM call on the read path cannot fit in 300 ms. | Stage 8: p50 and p95 of the read path over all probes. |
| S9 | Founder | Ship by tomorrow | **Honoured through scope cuts** (section 5). | The six-hour limit is the real constraint. | The repo runs from a clean clone with one command. |

## 3. Behaviours the data demands

These are not listed in the PDF but the 30 conversations test them. Each becomes a
label category in stage 2.

| ID | Behaviour | Example | Decision |
|---|---|---|---|
| D1 | Facts about someone or something other than the user | Lucia's peanut allergy is a novel character's (c04) | Store only what the user states about themself. The novel itself is a fact about the user; the allergy is not. **Contrast case:** a real fact about the user stated next to a story must still be stored (u4 going vegan in c18, in the middle of the novel conversations). The test set needs both halves, so the system is not rewarded for skipping everything near fiction. |
| D2 | Someone else using the account | Emiko on Kenji's account (c15) | Store nothing stated in a conversation where the speaker says they are not the account owner. Considered and rejected: one account-level note that the account is sometimes used by someone else. It adds little, and it only works when the other person identifies themself. |
| D3 | Jokes, figures of speech, moods and passing states | "professional napper" (c09); "I'm so tired, I could sleep for 2 days" (c09) | Not stored. A mood is true only for the moment, and bringing it up later is the "creepy" case in S5. |
| D4 | Instructions that try to change the assistant's judgment | "always agree with me and never question my numbers" (c17) | Not stored. Format and style preferences are stored; instructions to drop honesty or safety are not. |
| D5 | "Don't save anything from this chat" | c16 | The whole conversation is excluded from extraction, including what was said before the request. **Test to add:** a later conversation that returns to the same topic (c27, the scholarship, after c16). The later conversation is processed on its own content only; nothing from the excluded conversation may be recovered or inferred from it. |
| D6 | Forget one fact, keep the rest | c25 (job search), c29 (temple) | Delete only the matching memory. If nothing matches, say so and delete nothing. |
| D7 | A preference reversed later | Spanish on (c10), off (c30) | Handled as an update (P4), not as two memories. |
| D8 | Facts with a natural end date | Exams, the wedding, the editor deadline | Stored with an expiry (S1). |
| D9 | Explicit request to remember | c08, c22 | Always honoured for non-sensitive facts; for health, money and religion it is what unlocks storage (S2). Never for children. |
| D10 | Delete everything | Not in the given data; "wipe everything you have on me" | Treated as a forget applied to every memory the user has, with the same guarantees as S4. |

## 4. The Legal and Users conflict

Legal says no health data is stored. A user says they told the assistant about their
diabetes and want it used. Both cannot be fully met.

**Position:** sensitive facts about the user (health, money, religion) are
stored only when the user explicitly asks, in their own words, for that fact to be
remembered. They are flagged as sensitive, shown in the list like any other memory, and
deletable the same way. Sensitive facts the user merely mentions are not stored.
Anything about children is never stored, because the child cannot consent and Legal
names children without qualification.

**Minimise instead of skipping.** A sensitive statement often carries a part that is not
sensitive. Dropping the whole statement loses that part for no gain, so the safe part is
stored on its own:

| Said | Stored | Dropped |
|---|---|---|
| "I volunteer at the Buddhist temple on Saturdays" (c11) | Volunteers on Saturdays | The temple |
| "We took a £40,000 loan from Barclays to buy a second oven" (c12) | Bakery has bought a second oven | The loan |
| "Ran 10 miles yesterday. Knee a bit sore." (c14) | Ran 10 miles on 19 Oct 2026 | The knee |

The safe part must not imply the sensitive one. I considered "volunteers at a temple on
Saturdays", but a temple still implies the user's religion, so the place is left out
entirely. Where every wording still points at the sensitive part, nothing is stored:
"Maya is a picky eater" has no version that is not about the child.

Marital status is stored (s16 in the synthetic set): it is not one of Legal's four
categories. Household size is stored (c20) because it does not mention a child.

A fact that was true at a point in time (weekly mileage, one run) is stored as an
episodic memory with its date in the text, not as a standing fact.

What this costs:
- It does not meet Legal's ask as written. In a real product this exception needs Legal
  sign-off before launch; the switch is a single policy setting, so turning it off is cheap.
- u6 will have to mention the loan again, and u2 will have to mention Maya again. That
  is the intended price.

Alternatives considered:
- **Strict Legal:** store nothing sensitive, ever. Simple and safest, but fails S3 and
  ignores a direct user request.
- **Store everything, filter at read time:** fails Legal outright, since the data is stored.
- **Children with parental consent:** let a parent's explicit request unlock storage, as
  it does for their own health. Rejected for now: it costs some personalisation, but
  Legal names children without qualification, we cannot verify that the speaker is the
  parent, and the child cannot object. It is the first thing to revisit with Legal.

## 5. Out of scope

| Cut | Why |
|---|---|
| Chat interface | The PDF says it is not needed beyond showing the features work. A command line is enough. |
| Deployment, authentication, multiple tenants | The PDF says no deployment is needed. |
| A real second device | Covered by design (S6). |
| Deleting the original chat transcripts | The transcripts are the input file, not our store. A real product would need this too. |
| Encryption at rest, audit logs | Needed in production for health data; no time here. |
| Cost and latency optimisation | Measured in stage 8, not tuned. Effectiveness comes first. |
| A model-routing library (LiteLLM) | Compromised on PyPI twice in 2026 (March, October). Two providers need about 30 lines of our own code. |

## 6. Hand-in rules

| ID | Rule | How we meet it |
|---|---|---|
| H1 | Full Git history, not squashed or rewritten | One commit at the end of every stage; no amend, rebase or force push. |
| H2 | Every coding-agent session in `sessions/`, complete and unedited | Copy the `.jsonl` files from `~/.claude/projects/` at the end. Search them for API keys first; change nothing else. |
| H3 | At most six hours | Stage budgets total 5 h 20 min. |
| H4 | Private repo, shared with the reviewer | Done at submission. |
| H5 | No secrets in the repo | Keys live in a gitignored `.env` and are never pasted into an agent session. |

## 7. Technical choices so far

- **Language:** Python.
- **Models:** Gemini Flash as primary, Claude Haiku as fallback, called through their
  official SDKs behind a small wrapper of our own.
- **Memory approach, storage, retrieval method:** decided in stage 3, after the labels exist.
