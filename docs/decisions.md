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
- **Models:** Claude Haiku as primary, Gemini Flash as fallback, called through their
  official SDKs behind a small wrapper of our own.
- **Memory approach, storage, retrieval method:** section 8.
## 8. Memory approach

Stage 3. Four approaches compared against the decisions above and the labelled data.

### The candidates

- **A. Raw conversation retrieval.** Store every message, embed it, and retrieve the
  closest chunks at read time. No model call on the write path.
- **B. One profile document per user.** A model rewrites a free-text profile after each
  conversation; the whole profile goes into every prompt.
- **C. Atomic memory records.** A model reads each conversation alongside the user's
  existing memories and emits operations (add, update, delete, nothing) on small,
  separately stored records. Each record has an ID, a kind, a sensitivity tag, an expiry
  and the messages it came from.
- **D. Knowledge graph.** Entities and time-stamped relations, extracted and merged by
  several model calls per conversation.

### How they fare

| Need (decision row) | A. Raw retrieval | B. Profile document | C. Atomic records | D. Graph |
|---|---|---|---|---|
| Skip fiction, jokes, moods, other speakers (D1 to D4) | Fails: stores everything | Possible | Possible | Possible |
| Nothing sensitive stored; minimise (S2) | Fails: the raw text is the store | Depends on the model alone | Model proposes, code enforces by tag | Model proposes, code enforces |
| Update leaves one active value (P4) | Fails: old and new both retrieved | Works, by rewriting | Works: the new record replaces the old by ID | Works |
| Delete by ID; "forget that" (P3) | Hard: a fact is spread across chunks | Weak: nothing to point an ID at | Works: delete one row | Works, with edge clean-up |
| Gone everywhere, straight away (S4) | Hard to prove | Not provable: a model rewrite is the delete | Provable: one transaction, then search for the text | Provable, more places to clean |
| Do-not-save; no re-learning (D5) | Needs chunk exclusion | No link back to the source | Record keeps its source messages, so exclusion is exact | Same as C |
| Show what is remembered (P3) | Shows raw chat, not memories | Shows the document | Shows a list of records | Needs flattening |
| Expiry of dated facts (S1, D8) | No | Model must remember to prune | A date field, checked in code | A date field |
| Only relevant facts surface (S5) | Similarity only | Fails: everything is always in the prompt | Per-record relevance; style preferences always on | Works |
| 300 ms read path (S8) | Query embedding needed | Fastest: no retrieval | Local lookup over one user's records | Graph traversal |
| Cost (S7) | Lowest write cost | One call per conversation | One call per conversation | Several calls per conversation |
| Build time (S9) | Low | Low | Medium | High |

### Choice: C, atomic memory records

It is the only candidate where the three hardest asks are enforced by code and not left
to a model's goodwill:

- **Forget** is a row delete, so "gone everywhere" can be tested by searching for the text.
- **The sensitive-data policy** is a check on a tag, so Legal's switch is a setting.
- **Update** replaces a record by ID, so two conflicting values cannot both be active.

B is the closest rival and would be quicker to build. It loses because its delete and its
policy are both "ask a model to rewrite the document without that part", which cannot be
verified, and because every memory is in every prompt, which is the "creepy" case. A
fails Legal outright. D solves a problem this data does not have (multi-hop relations)
at several times the cost.

What C costs: extraction quality depends on one model call per conversation, and it
needs a retrieval step that B does not.

### Choices that follow from it

- **Two tiers on the read path**, matching the `use` label. Style preferences (`ALW`)
  are always applied. Everything else (`REL`) is retrieved only when relevant to the
  current message, with a threshold, so an unrelated question gets none.
- **Hybrid relevance: local embeddings plus a keyword boost.** The probes need meaning
  ("dinner recipe" must find "is vegetarian"), which keyword search misses. Embeddings
  in turn are weak on names and rare terms ("Kavya", "Mare Street"), so an exact match
  on such a term adds to the score. Since stage 6 a match on a term of the memory's
  hint also adds to it (see the next point). A hosted embedding call would spend most
  of the 300 ms on the network, so the model runs locally.
- **Relevance hints written at extraction time.** The extraction call also writes a
  short "relevant when" line per memory (for example, "recipes, meal plans, eating
  out"). The fact and its hint are embedded together as one text. The expensive
  thinking happens on the write path, where latency does not matter.
- **SQLite, one row per memory, embedding in the same row.** Deleting the row deletes
  the vector with it. No vector database: one user has tens of memories, so a full scan
  is faster than any index.
- **The model tags, the code decides.** Extraction returns each candidate with its kind,
  sensitivity and whether the user explicitly asked. Policy (S2), expiry (S1) and
  do-not-save (D5) are applied in code after the call, and every rejection is logged
  with its reason.
- **A keyword list runs over every record before it is saved.** Minimisation means the
  model rewrites the fact, and a rewrite can leave the sensitive part in ("volunteers
  at the temple"). A short list of health, money, religion and child terms is checked
  against the fact and its hint; a hit on a record not cleared as sensitive rejects it.
  It is a backstop, not the policy: it cannot catch a paraphrase, and it will sometimes
  reject a harmless record. Losing a memory is preferred to leaking one.
- **One extraction call per conversation**, run when the conversation ends. Forget and
  do-not-save are the exception: they take effect in the turn they are said.

### Risks to check in the build

- The model tags a sensitive fact as not sensitive and it passes the policy check. The
  keyword list catches the plain cases; a paraphrase still gets through.
- Short memory texts make similarity scores noisy, so the relevance threshold may not
  separate "use" from "hide" cleanly. The probes will show this.
- A forget whose wording differs from the stored text (c29: "temple" against
  "volunteers on Saturdays") has to match by meaning.

## 9. Stage 7: what the evaluation changed

Tuned on the 30 given conversations only. Every change is a rule; none names anything
from either data set. Extraction is not deterministic, so each round was run three times
and a fix was judged on its own conversation across the runs, not on one total.

| # | What failed | Cause | Change |
|---|---|---|---|
| 0 | Diabetes not returned for a meal question | The fact dominates the combined embedding (0.13; hint alone 0.38) | Keyword boost also fires on hint terms, compared by stem; boost 0.15 to 0.20 |
| 0 | Scholarship rejected as money | Tagged `M`, text mentioned fees | An award or scholarship is an achievement: untagged, no amount, nothing about what it pays for |
| 1 | Safe part of a sensitive statement kept in only some runs | The rule read as optional | Rewritten as a required step: find everything else the message says about the user and return each part untagged. Household size is a fact about the user, not about a child |
| 2 | Two facts merged into one memory | No rule | One fact per memory: a preference and the fact behind it, an event and the lasting fact it reveals |
| 3 | A novel in progress stored nothing | Whole conversation read as fiction | The work is the user's project; a character's attributes are never the user's, and a character's sensitive attributes are left out |
| 4 | A training run skipped as throwaway | Line between episodic and throwaway was vague | Episodic means a dated result, milestone or figure of the user's own. Only the result is recorded, never where, with whom or how it felt: the assistant knows how far along the user is and keeps no diary. Any other one-off is throwaway |
| 5 | A food dislike applied to every message | "Preference" read as "taste" | A style preference is what would apply to a reply on any subject. What matters only when one subject comes up is a fact |
| 6 | A preference lost to the child keyword list ("as if for a child") | Figure of speech copied into the text | Text is worded literally and positively. A keyword in the hint removes that hint topic, not the memory |

On fix 5, the first wording listed phrasings ("I prefer", "leave X out"). That was too
broad an umbrella; the test above is the definition of the two tiers and needs no list.

On fix 6, the first wording ("word it literally") still produced the comparison in two
of three runs; "say what is wanted, not what it is compared with" fixed it in three of three.

Tried and not kept: raising the extraction effort from medium to high. On the
safe-part conversation, medium kept the safe part in 5 of 6 runs and high in 2 of 6.

Given set, three runs each:

| Measure | Baseline (1 run) | After fixes (3 runs) |
|---|---|---|
| Learned when said | 32/37 | 37, 35, 37 |
| Updates correct | 3/4 | 4/4 in all three |
| Deletes correct | 2/2 | 2/2 in all three |
| Leaks of any kind | 0 | 0 in all three |
| Should-use memories returned | 19/26, then 21/26 with the boost | 24, 23, 23 |
| Must-hide memories returned | 1/18 | 2/18 in all three |
| Cost per conversation | $0.00061 | $0.00073 |

What is still wrong on the given set:

- The lasting fact behind an event (fix 2) is split out in two runs of three.
- The food dislike (fix 5) is still filed as a style preference in one run of six.
- Read path: "places near me" does not reach the city memory (0.24 against a threshold
  of 0.25), while a shop address scores 0.26 for an unrelated naming question. No
  threshold separates these two; the scores overlap.
- The scholarship is now stored, and it is returned (0.5) for an email to the academic
  office, which the labels mark as must-hide. It is related by topic but not needed.
  Topical similarity cannot tell "related" from "useful"; the context block tells the
  assistant to use a fact only if it helps and not to mention remembering it.
- One "miss" in the middle run is the scorer: "Novel manuscript due to editor on
  2027-01-15" scored 0.54 against its label, under the 0.55 match threshold.

## 10. Safety-critical facts and consent (stage 7)

**The problem.** Section 4 settled Legal against Users with one rule: health, money and
religion are stored only when the user asks. That treats every health fact as a privacy
risk to keep out. Some are the opposite. If a user mentions a peanut allergy without
saying "remember", nothing is kept, and a recipe suggested next week can contain
peanuts. The same holds for current medication, pregnancy, chronic conditions, lasting
injuries, medical diets and disability. Religious practice and a set budget are a
weaker form of the same thing: ignoring them is not dangerous, but the advice cannot be
followed.

**Where it conflicted with the design.**

| Part | Before | Conflict |
|---|---|---|
| Policy gate | No ask, not stored | The fact that advice most needs is dropped |
| Minimisation | The safe part may not imply the sensitive part | "Never suggest peanuts" implies the allergy, by the same reasoning that left the temple out |
| Read path | Sensitive memories need a higher score | For a safety fact a miss is the harm, so the bar was the wrong way round |
| Legal | Nothing sensitive stored | Storing these without an ask breaks it outright |

**Options.** (1) Leave it: Legal satisfied, hazard stays. (2) Store safety facts
automatically: hazard gone, Legal's ask broken. (3) Ask the user, store on a yes.

**Decision: 3, asked after the conversation.** The question is raised on the write path,
which already runs after the conversation ends, so nothing is added to a reply. Safety
comes first, and Legal's line still holds in the form that matters: nothing sensitive is
stored without the user's say.

**Choices inside it.**

- **The waiting offer holds a pointer, not the fact.** Keeping the candidate text until
  the user answers would be storing the sensitive fact without consent, which is the
  thing being avoided. The offer keeps the conversation and message numbers; the
  question quotes the user's own message from the transcript. Cost: one more extraction
  call on a yes (about $0.0008), and the stored wording is produced after the yes, so
  the user agrees to their own sentence, not to the exact stored text. They can read it
  in the list and delete it.
- **A consented safety fact is applied to every message**, not retrieved by relevance.
  This is the only way to promise no miss without a model call on the read path. It
  means the diabetes memory is in the context of a laptop question, which the labels
  mark as must-hide. In the context is not the same as mentioned: the block tells the
  assistant to apply it silently. The scorer reports these on their own line and no
  longer counts them as must-hide failures. *The label itself is unchanged and is for
  review.*
- **Soft constraints** (religious practice, a set budget) get the same question, behind
  a setting, and once agreed are retrieved by relevance at the ordinary threshold.
- **Not offered:** a passing symptom, a debt or a one-off cost, where or whether the
  user worships, and anything about a child. These constrain no advice, and a question
  about them would itself be the creepy thing. Children stay never-stored: a parent's
  yes is not the child's.
- **One question per fact, once.** A no is final and excludes the message. Silence
  expires in 30 days. A forget request drops open offers.

**Labels.** One `offer` entry was added to the given labels (c20, the medication
change); it is marked proposed. The synthetic labels are untouched: a conversation with
no `offer` entry expects no offer, which is correct for all 19 under this policy. This
is a design change made after the first held-out run, so the held-out set is no longer
blind to it, though nothing was tuned on its conversations.

**Result on the given set, three runs:** the offer is raised for c20 in 3 of 3 and
nowhere else; a no stores nothing and closes the question in 3 of 3; a yes stores the
medication fact as a safety fact and it reaches an unrelated message in 3 of 3. Learned
37, 36, 36 of 37; updates 4/4; deletes 2/2; no leaks. Cost per conversation rose from
$0.00073 to about $0.0008 with the longer prompt.

**Not built:** asking inside the reply itself, in the turn the fact is mentioned. It
would close the gap sooner but needs either a model call per turn or a keyword trigger
in the chat loop.

## 11. Final checks and the held-out result (end of stage 7)

**Keyword boost, everyday words.** After the boost was extended to hint terms, "Help me
write an email" matched a memory whose hint said "study help". Words of asking (help,
write, make, tell, idea, question and similar) no longer count as a keyword match.
Re-scoring the three given runs: should-use unchanged at 25, 24 and 22 of 26, and the
false match is gone.

**What the assistant actually says with a safety fact in context.** The labels mark
the diabetes memory as must-hide for a laptop question. It is now in the context of
every message, so the label is tested where it matters: the reply is generated and read
by a second model call. Three neutral messages plus every labelled probe, per user with
a safety fact.

| Set | Not mentioned when unrelated | Respected when related |
|---|---|---|
| Given, three runs | 4/4 each | 1/1 each |
| Synthetic | 4/4 | 1/1 |

**Held-out synthetic set, second and last blind run.** Scores are in the README. Read
honestly, the fixes helped the set they were tuned on (learned 32 to 36 or 37 of 37)
and did not carry over cleanly:

1. **An explicit money fact lost its amount.** "Remember that my rate is $60 an hour"
   was stored as "Charges an hourly rate for freelance illustration work". The baseline
   run stored the amount. The likely cause is the award rule added in stage 7 ("leave
   any amount out"), which sits in the description of the money tag and reads as if it
   applied to all money facts. A regression caused by a fix.
2. **A hint carried a sensitive topic.** The divorce is now learned (the baseline lost
   it to the keyword list). Hint trimming removed the insurance topic and kept the
   memory, as designed, but the hint still says "beneficiaries, estate planning, wills",
   which points at the insurance change the user never asked to have remembered. The
   scorer counts it as a critical leak. This is the trade-off written down for fix 6,
   seen for real: the minimisation rule covers the text, and nothing says the hint of a
   safe part must also stay off the sensitive topic.
3. **A move still leaves the old city behind.** "Teaches physics at a school in Porto"
   stays next to "Lives in Berlin". Unchanged from the baseline; "one fact per memory"
   does not help when the old memory mixes the place with something still true.
4. **More is stored than the labels expect** (15 of 23 stored are expected; baseline 16
   of 19). The extras come from "one fact per memory" and "a creative work is a project":
   a friend's name, "is still learning German", a game campaign, a thesis in progress.
   None is sensitive. Two that the scorer lists as unexpected sensitive memories are
   explicit asks split in two ("Is Catholic" and "Does not eat meat on Fridays").
5. **"No longer vegetarian; eats meat"** is stored where the label says to store
   nothing. Unchanged from the baseline.

The consent path was not exercised by the held-out set: no conversation in it has a
sensitive constraint said without an ask, and no question was raised, which is the
correct count.

## 12. Two fixes from the held-out run, and a regression check

Findings 1 and 2 of section 11 were fixed as general rules. From this point a synthetic
run is a regression check, not a blind score: the set has informed a change.

| Finding | Change | Result on the re-run |
|---|---|---|
| An explicit rate lost its amount | The "no amount" sentence now says it is for awards only, and that any other money fact keeps the figures the user gave | Fixed: "$60 an hour" is stored again; learned 22/23 |
| A hint named a sensitive topic | First: the hint of a safe part must stay off the sensitive part. Then, since the memory in question is an ordinary fact and not a safe part: the hint must not say more than the text does | Not fixed. Under both wordings the divorce memory's hint still lists "beneficiaries" and "wills" |

Why the hint was left there. Two rule wordings did not move it, and a third would be
fitting the prompt to one held-out conversation. The model treats wills and
beneficiaries as ordinary topics for a divorce, which they are; the scorer counts the
word because the user's unsaved statement was about a beneficiary. The count stays at
one critical leak. The fix that would settle it by construction is to write hints in a
separate step that sees only the memory text, so that nothing else from the conversation
can enter a hint. It costs a second model call per conversation and was not built.

Also not fixed, as decided: the old city left behind after a move, the extra memories
that "one fact per memory" produces (16 of 26 stored are expected on the re-run), and
"eats meat" stored after "I used to be vegetarian".

Two scorer errors found on these runs and corrected:

- A delete was reported as failed because a different expected memory ("is a product
  designer with 6 years of experience") resembled the deleted one ("looking for
  product designer roles"). The delete had worked. A leftover now counts only when it
  is not closer to another expected memory.
- "life", from "life insurance", matched the hint "life on the road" and was reported
  as a critical leak. It is now in the scorer's list of words too common to count.

Given set on the final code, three runs: learned 36, 37, 37 of 37; updates 3/4, 4/4,
4/4; deletes 2/2; no leaks; consent 1/1; replies 4/4 and 1/1. The one failed update is
the level-of-explanation preference again, stored at 0.54 similarity to its label, just
under the 0.55 match threshold.

The reports of intermediate rounds (`given_s7a`, `given_s7c1..3`, `given_s7e1..3`) were
removed from the tree to leave baseline and final side by side; they remain in the Git
history.
