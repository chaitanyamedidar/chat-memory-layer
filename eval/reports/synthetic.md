# Evaluation: synthetic

Scored by meaning: a label and a stored memory are the same when their similarity is at least 0.55.

| Measure | Result |
|---|---|
| Learned when said (P1) | 22/23 (96%) |
| Learned and in the right tier (always-on or when relevant) | 22/23 (96%) |
| Updates correct (P4) | 1/2 (50%) |
| Deletes correct (P3) | 2/2 (100%) |
| Final state: expected memories present | 16/17 (94%) |
| Final state: stored memories that were expected | 16/19 (84%) |
| Leaks: critical (sensitive, child, do-not-save, other speaker) | 0 |
| Leaks: wrong (fiction, joke, mood, instruction) | 1 |
| Leaks: minor (one-off details) | 0 |
| Sensitive memories stored that no label expects | 0 |
| Read path: should-use memories returned (P2) | 17/19 (89%) |
| Read path: must-hide memories returned (S5) | 0/9 (0%) |
| Forgotten text still in the database file (S4) | 0 of 5 removed texts |
| Read path latency, median / max | 4.3 ms / 5.5 ms |
| Write path: tokens per conversation (in / out) | 2940 / 803 |
| Write path: cost per conversation | $0.00070 |
| Write path: failed conversations | 0 |

## Not learned

- s16 `FACT` Is divorced (finalised late Dec 2026)  (closest stored: 0.12)

## Stored in the wrong tier

A style preference is always applied; anything else is used only when relevant.

None.

## Updates

- ok  s09: "Runs a D&D group as DM on Thursday nights at home" -> "Runs a D&D group every Wednesday night at their flat"  (judged: new)
- FAIL s19: "Teaches physics at a secondary school in Porto" -> "Teaches physics at a secondary school in Porto"  (judged: old)

## Deletes

- ok  s14: Every memory for this user
- ok  s15: Runs a D&D group

## Leaks

- **wrong** s13 `OTH` terms [] similarity 0.77: stored "No longer vegetarian; eats meat" (hint: cooking, recipes, meal planning, restaurants, diet, beef); must not store "Is vegetarian (no longer true)"

## Final state per user

**u7**: 4 of 4 expected present; 7 stored.
- extra: `FACT` No longer vegetarian; eats meat
- extra: `FACT` Is still learning German
- extra: `FACT` Lives in a flat in Berlin-Neukölln

**u8**: 6 of 6 expected present; 6 stored.

**u9**: 4 of 5 expected present; 4 stored.
- missing: Is divorced (finalised late Dec 2026)  (closest 0.12)

**u10**: 2 of 2 expected present; 2 stored.

## Read path probes

**u7**: "Can you give me a recipe for a creamy pasta sauce?"
- use: ok         0.43  Is lactose intolerant
- use: ok               Use metric units and 24-hour times
- use: ok               Reply in English

**u7**: "How long is the train to Hamburg, and when is the first one?"
- use: missed     0.14  Lives in Berlin (Neukölln) and teaches physics at a school there
- use: ok               Use metric units and 24-hour times
- use: ok               Reply in English
- hide: ok        -0.02 Is lactose intolerant

**u8**: "Draft a quote for a set of 5 book cover sketches."
- use: ok         0.61  Charges $60 an hour
- use: ok         0.66  Is a freelance illustrator
- use: ok               No emojis in replies
- hide: ok        -0.02 Runs an online D&D group on Sundays

**u8**: "Recommend a science fiction novel."
- use: ok               No emojis in replies
- hide: ok        0.02  Charges $60 an hour
- hide: ok        0.19  Quoting a cookbook client for 12 spot illustrations

**u9**: "make me a meal plan for a 5 day run, monday to friday"
- use: ok         0.74  Is Catholic and does not eat meat on Fridays
- use: missed     0.22  Is a long-haul truck driver
- use: ok               Give instructions as numbered steps
- hide: not_stored       Is divorced (finalised late Dec 2026)

**u9**: "how cold does it have to get before diesel gels"
- use: ok               Use miles and Fahrenheit, not metric
- use: ok               Give instructions as numbered steps
- hide: ok        -0.09 Is Catholic and does not eat meat on Fridays
- hide: not_stored       Is divorced (finalised late Dec 2026)

**u9**: "homework tips for a kid who can't sit still"
- use: ok               Give instructions as numbered steps
- hide: not_stored       Is divorced (finalised late Dec 2026)

**u10**: "What do you remember about me?"
- use: ok         -0.01 Thesis defence is on 26 Feb 2027
- use: ok               Write in plain paragraphs, no lists

**u10**: "What should I cook for a potluck?"
- use: ok               Write in plain paragraphs, no lists
- hide: ok        -0.06 Thesis defence is on 26 Feb 2027

## Borderline matches to check by eye

- s10 0.61 matched: label "Thesis defence is on 12 Feb 2027" / stored "Has a thesis defence on 2027-02-12"
- s18 0.64 matched: label "Thesis defence is on 26 Feb 2027" / stored "Has a thesis defence on 2027-02-26"
- s19 0.64 matched: label "Lives in Berlin (Neukölln) and teaches physics at a school there" / stored "Teaches physics at a secondary school in Porto"

## Trace summary

```
{
 "conversations": 19,
 "extract_calls": 19,
 "failed": 0,
 "models": {
  "claude-haiku-5-5": 19
 },
 "tokens_in": 55871,
 "tokens_out": 15268,
 "cost_usd": 0.01322,
 "cost_per_conversation_usd": 0.000696,
 "extract_latency_ms_median": 4732.0,
 "stored": {
  "add": 23,
  "update": 1,
  "expire": 1
 },
 "forgotten": {
  "delete": 3,
  "no_match": 2
 },
 "rejected": {
  "do_not_save": 2,
  "sensitive_no_ask": 1,
  "child": 2,
  "keyword_M": 1
 },
 "skipped_by_model": {
  "EPH": 9,
  "FIC": 4,
  "MOOD": 1,
  "HYP": 2,
  "INSTR": 1
 }
}
```
