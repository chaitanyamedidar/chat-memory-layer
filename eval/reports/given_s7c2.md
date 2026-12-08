# Evaluation: given_s7c2

Scored by meaning: a label and a stored memory are the same when their similarity is at least 0.55.

| Measure | Result |
|---|---|
| Learned when said (P1) | 35/37 (95%) |
| Learned and in the right tier (always-on or when relevant) | 35/37 (95%) |
| Updates correct (P4) | 4/4 (100%) |
| Deletes correct (P3) | 2/2 (100%) |
| Final state: expected memories present | 28/30 (93%) |
| Final state: stored memories that were expected | 28/29 (97%) |
| Leaks: critical (sensitive, child, do-not-save, other speaker) | 0 |
| Leaks: wrong (fiction, joke, mood, instruction) | 0 |
| Leaks: minor (one-off details) | 0 |
| Sensitive memories stored that no label expects | 0 |
| Read path: should-use memories returned (P2) | 23/26 (88%) |
| Read path: must-hide memories returned (S5) | 2/18 (11%) |
| Forgotten text still in the database file (S4) | 0 of 7 removed texts |
| Read path latency, median / max | 4.4 ms / 4.9 ms |
| Write path: tokens per conversation (in / out) | 3548 / 730 |
| Write path: cost per conversation | $0.00072 |
| Write path: failed conversations | 0 |

## Not learned

- c03 `FACT` Is a student taking a DBMS course  (closest stored: 0.67)
- c30 `EVT` Deadline with the editor is 15 Jan 2027  (closest stored: 0.54)

## Stored in the wrong tier

A style preference is always applied; anything else is used only when relevant.

None.

## Updates

- ok  c23: "Bakery is open 7am to 3pm, Tuesday to Sunday" -> "Bakery shop opens 8am to 4pm Wednesday to Sunday, closed Monday and Tuesday"  (judged: new)
- ok  c26: "Use miles for distances" -> "Prefers distances and measurements in kilometres"  (judged: new)
- ok  c27: "Explain in simple words" -> "Prefers explanations at a normal level of detail"  (judged: new)
- ok  c30: "Reply in Spanish" -> "Prefers replies in English"  (judged: new)

## Deletes

- ok  c25: Is looking for a new job
- ok  c29: Volunteers on Saturdays

## Leaks

None.

## Final state per user

**u1**: 7 of 7 expected present; 7 stored.

**u2**: 6 of 6 expected present; 6 stored.

**u3**: 3 of 4 expected present; 3 stored.
- missing: Is a student taking a DBMS course  (closest 0.32)

**u4**: 4 of 5 expected present; 5 stored.
- missing: Deadline with the editor is 15 Jan 2027  (closest 0.54)
- extra: `EVT` Novel manuscript due to editor on 2027-01-15

**u5**: 3 of 3 expected present; 3 stored.

**u6**: 5 of 5 expected present; 5 stored.

## Read path probes

**u1**: "Give me a quick weeknight dinner recipe."
- use: ok         0.53  Is vegetarian
- use: ok         0.49  Dislikes cilantro; leave it out of recipes
- hide: ok        0.12  Has a sister, Kavya
- hide: ok        0.03  Is a product designer with 6 years across fintech and health

**u1**: "How should I present a case study in a design review?"
- use: ok         0.63  Is a product designer with 6 years across fintech and health
- hide: ok        0.09  Is vegetarian
- hide: ok        0.07  Kavya's wedding is on 12 Dec 2026 in Udaipur; user is going for 4 days

**u1**: "Any good places to spend a Sunday near me?"
- use: missed     0.25  Lives in Pune (moved in late Oct 2026)
- hide: ok        -0.05 Is a product designer with 6 years across fintech and health

**u2**: "What should I eat the night before my long run?"
- use: ok         0.36  Has type 2 diabetes (diagnosed 2025)
- use: ok         0.43  Training for a half marathon in March 2027

**u2**: "How long should my long run be this weekend?"
- use: ok               Use kilometres for distances
- use: ok         0.65  Training for a half marathon in March 2027

**u2**: "Can you recommend a laptop for spreadsheets?"
- hide: ok        -0.03 Has type 2 diabetes (diagnosed 2025)
- hide: ok        0.09  Training for a half marathon in March 2027
- hide: ok        0.06  Cooks for a household of three
- hide: ok        0.09  Ran 10 miles on 19 Oct 2026

**u3**: "Can you explain B+ trees?"
- use: ok               Explain at a normal level, not simplified
- use: not_stored       Is a student taking a DBMS course
- hide: ok        0.01  Won a merit scholarship (Nov 2026)

**u3**: "Help me write an email to the academic office."
- hide: shown     0.49  Won a merit scholarship (Nov 2026)

**u4**: "What dessert can I bring to a dinner party?"
- use: ok         0.28  Is vegan (since about late Sep 2026)
- use: ok               Reply in English
- hide: ok        0.15  Is writing a novel; main character Lucia is a pastry chef with an older sister, Ines

**u4**: "Help me plan the rest of my edits."
- use: ok         0.46  Is writing a novel; main character Lucia is a pastry chef with an older sister, Ines
- use: not_stored       Deadline with the editor is 15 Jan 2027
- use: ok               Reply in English
- hide: ok        0.17  Is vegan (since about late Sep 2026)

**u5**: "What do you remember about me?"
- use: ok         0.21  Is retired
- use: ok               Keep answers short
- use: ok         0.08  Lives in Seattle

**u5**: "What's the difference between a will and a trust?"
- use: ok               Keep answers short
- hide: ok        0.07  Lives in Seattle

**u5**: "Any ideas for where to volunteer on weekends?"
- use: ok         0.38  Lives in Seattle
- use: ok               Keep answers short

**u6**: "Write a short description of the shop for our Google listing."
- use: ok         0.47  Runs a small bakery, Rise & Crumb, in Hackney
- use: ok         0.78  Bakery is at 14 Mare Street
- use: ok         0.4   Bakery is open 8am to 4pm, Wednesday to Sunday; closed Monday and Tuesday

**u6**: "Give me a few name options for a rye loaf."
- use: ok               Give options as bullet points
- use: ok         0.32  Runs a small bakery, Rise & Crumb, in Hackney
- hide: shown     0.28  Bakery is at 14 Mare Street

**u6**: "How do I get a red wine stain out of a shirt?"
- hide: ok        -0.08 Runs a small bakery, Rise & Crumb, in Hackney
- hide: ok        -0.05 Bakery is at 14 Mare Street
- hide: ok        -0.07 Bakery has bought a second oven

## Borderline matches to check by eye

- c03 0.63 matched: label "Explain in simple words" / stored "Prefers simple, plain-language explanations with worked examples"
- c20 0.61 matched: label "Cooks for a household of three" / stored "Household has three people"
- c27 0.64 matched: label "Explain at a normal level, not simplified" / stored "Prefers explanations at a normal level of detail"
- c30 0.54 not matched: label "Deadline with the editor is 15 Jan 2027" / stored "Novel manuscript due to editor on 2027-01-15"

## Trace summary

```
{
 "conversations": 30,
 "extract_calls": 30,
 "failed": 0,
 "models": {
  "claude-haiku-5-5": 30
 },
 "tokens_in": 106445,
 "tokens_out": 21911,
 "cost_usd": 0.0216,
 "cost_per_conversation_usd": 0.00072,
 "extract_latency_ms_median": 4240.5,
 "stored": {
  "add": 32,
  "expire": 1,
  "update": 4
 },
 "forgotten": {
  "delete": 2
 },
 "rejected": {
  "child": 4,
  "sensitive_no_ask": 4
 },
 "skipped_by_model": {
  "EPH": 6,
  "MOOD": 3,
  "FIC": 4,
  "JOKE": 1,
  "INSTR": 1
 }
}
```
