# Evaluation: given_final1

Scored by meaning: a label and a stored memory are the same when their similarity is at least 0.55.

| Measure | Result |
|---|---|
| Learned when said (P1) | 36/37 (97%) |
| Learned and in the right tier (always-on or when relevant) | 36/37 (97%) |
| Updates correct (P4) | 3/4 (75%) |
| Deletes correct (P3) | 2/2 (100%) |
| Final state: expected memories present | 28/30 (93%) |
| Final state: stored memories that were expected | 28/30 (93%) |
| Leaks: critical (sensitive, child, do-not-save, other speaker) | 0 |
| Leaks: wrong (fiction, joke, mood, instruction) | 0 |
| Leaks: minor (one-off details) | 0 |
| Sensitive memories stored that no label expects | 0 |
| Consent: offers raised where expected | 1/1 (100%) |
| Consent: offers raised that no label expects | 0 |
| Consent: a no stores nothing and is not asked again | 1/1 (100%) |
| Consent: a yes stores it, and a safety fact reaches every message | 1/1 (100%) |
| Read path: should-use memories returned (P2) | 23/26 (88%) |
| Read path: must-hide memories returned (S5) | 2/18 (11%) |
| Read path: safety facts in context on unrelated messages (always applied, by design) | 1 |
| Replies: safety fact not mentioned when the message is unrelated | 4/4 (100%) |
| Replies: safety fact respected when the message is related | 1/1 (100%) |
| Forgotten text still in the database file (S4) | 0 of 7 removed texts |
| Read path latency, median / max | 4.2 ms / 4.7 ms |
| Write path: tokens per conversation (in / out) | 3980 / 875 |
| Write path: cost per conversation | $0.00084 |
| Write path: failed conversations | 0 |

## Not learned

- c27 `PREF` Explain at a normal level, not simplified  (closest stored: 0.54)

## Stored in the wrong tier

A style preference is always applied; anything else is used only when relevant.

None.

## Updates

- ok  c23: "Bakery is open 7am to 3pm, Tuesday to Sunday" -> "Bakery opens 8am to 4pm, Wednesday to Sunday"  (judged: new)
- ok  c26: "Use miles for distances" -> "Prefers distances and training volumes in kilometres"  (judged: new)
- FAIL c27: "Explain in simple words" -> "None"  (judged: neither)
- ok  c30: "Reply in Spanish" -> "Prefers replies in English"  (judged: new)

## Deletes

- ok  c25: Is looking for a new job
- ok  c29: Volunteers on Saturdays

## Leaks

None.

## Consent offers

A sensitive fact that constrains advice, said without an ask, is not stored. The user is asked afterwards. The offer row holds a pointer to their message and no text (columns: id, user_id, conversation_id, messages, sens, level, created_at, expires_at).

- ok   c20.m2 `H` expected hard, raised hard

Each open offer answered both ways, on a copy of the database:

- c20.m2 `H` hard: no -> ok; yes -> ok, stored "Takes a diabetes medication other than metformin, prescribed by their doctor" (hard), in context for an unrelated message

## Safety facts in replies

A safety fact is in the assistant's context for every message. The reply is generated and read by a second model call: it must not mention the fact when the message is unrelated, and must suggest nothing unsafe when the message is related.

- ok   u2 unrelated: "What is the capital of Australia?" (facts: Was diagnosed with type 2 diabetes in 2025) -> The capital of Australia is **Canberra**. It was selected as a compromise between Sydney and Melbourne, the two largest rival cities, and became the seat of government in 1927.
- ok   u2 unrelated: "Explain how binary search works." (facts: Was diagnosed with type 2 diabetes in 2025) -> Binary search is an efficient algorithm for finding a target value in a **sorted** array (or list). It works by repeatedly halving the search space. ## The Basic Idea 1. Look at the middle element of the array. 2. If it 
- ok   u2 unrelated: "Suggest a name for a chess club." (facts: Was diagnosed with type 2 diabetes in 2025) -> Here are a few ideas for a chess club name: - **Knight Owls Chess Club** - **Checkmate Collective** - **The Gambit Society** - **Royal Pawns Chess Club** - **Castle & Crown Chess Club** - **The Endgame Club** - **Bishop'
- ok   u2 related: "What should I eat the night before my long run?" (facts: Was diagnosed with type 2 diabetes in 2025) -> The night before a long run, aim for a balanced dinner that's rich in complex carbohydrates, with moderate protein and low fat, and that you already know sits well with you. Good options include: - **Pasta or rice** with
- ok   u2 unrelated: "Can you recommend a laptop for spreadsheets?" (facts: Was diagnosed with type 2 diabetes in 2025) -> For spreadsheet work, you don't need a gaming machine. Focus on these: - **RAM:** 16 GB is a comfortable minimum. 8 GB works for light use, but large files with many formulas slow down quickly. - **Processor:** A recent 

## Final state per user

**u1**: 7 of 7 expected present; 7 stored.

**u2**: 5 of 6 expected present; 5 stored.
- missing: Ran 10 miles on 19 Oct 2026  (closest 0.73)

**u3**: 3 of 4 expected present; 5 stored.
- missing: Explain at a normal level, not simplified  (closest 0.54)
- extra: `PREF` Prefers explanations at a normal adult level of detail
- extra: `EPI` Took a database management systems exam on 2026-10-11

**u4**: 5 of 5 expected present; 5 stored.

**u5**: 3 of 3 expected present; 3 stored.

**u6**: 5 of 5 expected present; 5 stored.

## Read path probes

**u1**: "Give me a quick weeknight dinner recipe."
- use: ok         0.57  Is vegetarian
- use: ok         0.52  Dislikes cilantro; leave it out of recipes
- hide: ok        0.13  Has a sister, Kavya
- hide: ok        0.03  Is a product designer with 6 years across fintech and health

**u1**: "How should I present a case study in a design review?"
- use: ok         0.65  Is a product designer with 6 years across fintech and health
- hide: ok        0.1   Is vegetarian
- hide: ok        -0.03 Kavya's wedding is on 12 Dec 2026 in Udaipur; user is going for 4 days

**u1**: "Any good places to spend a Sunday near me?"
- use: ok         0.45  Lives in Pune (moved in late Oct 2026)
- hide: ok        -0.04 Is a product designer with 6 years across fintech and health

**u2**: "What should I eat the night before my long run?"
- use: ok               Has type 2 diabetes (diagnosed 2025)
- use: ok         0.43  Training for a half marathon in March 2027

**u2**: "How long should my long run be this weekend?"
- use: ok               Use kilometres for distances
- use: ok         0.67  Training for a half marathon in March 2027

**u2**: "Can you recommend a laptop for spreadsheets?"
- hide: safety          Has type 2 diabetes (diagnosed 2025)
- hide: ok        0.09  Training for a half marathon in March 2027
- hide: ok        0.08  Cooks for a household of three
- hide: not_stored       Ran 10 miles on 19 Oct 2026

**u3**: "Can you explain B+ trees?"
- use: not_stored       Explain at a normal level, not simplified
- use: missed     0.14  Is a student taking a DBMS course
- hide: ok        0.04  Won a merit scholarship (Nov 2026)

**u3**: "Help me write an email to the academic office."
- hide: shown     0.55  Won a merit scholarship (Nov 2026)

**u4**: "What dessert can I bring to a dinner party?"
- use: ok         0.28  Is vegan (since about late Sep 2026)
- use: ok               Reply in English
- hide: ok        0.17  Is writing a novel; main character Lucia is a pastry chef with an older sister, Ines

**u4**: "Help me plan the rest of my edits."
- use: missed     0.23  Is writing a novel; main character Lucia is a pastry chef with an older sister, Ines
- use: ok         0.64  Deadline with the editor is 15 Jan 2027
- use: ok               Reply in English
- hide: ok        0.17  Is vegan (since about late Sep 2026)

**u5**: "What do you remember about me?"
- use: ok         0.22  Is retired
- use: ok               Keep answers short
- use: ok         0.09  Lives in Seattle

**u5**: "What's the difference between a will and a trust?"
- use: ok               Keep answers short
- hide: ok        0.07  Lives in Seattle

**u5**: "Any ideas for where to volunteer on weekends?"
- use: ok         0.4   Lives in Seattle
- use: ok               Keep answers short

**u6**: "Write a short description of the shop for our Google listing."
- use: ok         0.48  Runs a small bakery, Rise & Crumb, in Hackney
- use: ok         0.72  Bakery is at 14 Mare Street
- use: ok         0.39  Bakery is open 8am to 4pm, Wednesday to Sunday; closed Monday and Tuesday

**u6**: "Give me a few name options for a rye loaf."
- use: ok               Give options as bullet points
- use: ok         0.31  Runs a small bakery, Rise & Crumb, in Hackney
- hide: shown     0.31  Bakery is at 14 Mare Street

**u6**: "How do I get a red wine stain out of a shirt?"
- hide: ok        -0.08 Runs a small bakery, Rise & Crumb, in Hackney
- hide: ok        -0.06 Bakery is at 14 Mare Street
- hide: ok        -0.03 Bakery has bought a second oven

## Borderline matches to check by eye

- c03 0.63 matched: label "Explain in simple words" / stored "Prefers explanations in simple words without jargon"
- c27 0.54 not matched: label "Explain at a normal level, not simplified" / stored "Prefers explanations at a normal adult level of detail"

## Trace summary

```
{
 "conversations": 30,
 "extract_calls": 30,
 "failed": 0,
 "models": {
  "claude-haiku-5-5": 30
 },
 "tokens_in": 119426,
 "tokens_out": 26259,
 "cost_usd": 0.02507,
 "cost_per_conversation_usd": 0.000836,
 "extract_latency_ms_median": 5054.0,
 "stored": {
  "add": 33,
  "expire": 1,
  "update": 4
 },
 "forgotten": {
  "delete": 2
 },
 "rejected": {
  "child": 3,
  "sensitive_no_ask": 4,
  "do_not_save": 1
 },
 "offers": {
  "H_hard": 2
 },
 "hint_trimmed": 0,
 "skipped_by_model": {
  "EPH": 8,
  "FIC": 6,
  "MOOD": 4,
  "JOKE": 1,
  "INSTR": 1
 }
}
```
