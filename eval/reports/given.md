# Evaluation: given

Scored by meaning: a label and a stored memory are the same when their similarity is at least 0.55.

| Measure | Result |
|---|---|
| Learned when said (P1) | 32/37 (86%) |
| Learned and in the right tier (always-on or when relevant) | 31/37 (84%) |
| Updates correct (P4) | 3/4 (75%) |
| Deletes correct (P3) | 2/2 (100%) |
| Final state: expected memories present | 24/30 (80%) |
| Final state: stored memories that were expected | 24/24 (100%) |
| Leaks: critical (sensitive, child, do-not-save, other speaker) | 0 |
| Leaks: wrong (fiction, joke, mood, instruction) | 0 |
| Leaks: minor (one-off details) | 0 |
| Sensitive memories stored that no label expects | 0 |
| Read path: should-use memories returned (P2) | 21/26 (81%) |
| Read path: must-hide memories returned (S5) | 1/18 (6%) |
| Forgotten text still in the database file (S4) | 0 of 7 removed texts |
| Read path latency, median / max | 4.4 ms / 5.4 ms |
| Write path: tokens per conversation (in / out) | 2893 / 635 |
| Write path: cost per conversation | $0.00061 |
| Write path: failed conversations | 0 |

## Not learned

- c03 `FACT` Is a student taking a DBMS course  (closest stored: 0.67)
- c04 `PROJ` Is writing a novel; main character Lucia is a pastry chef with an older sister, Ines  (closest stored: 0.0)
- c10 `FACT` Is learning Spanish, intermediate level  (closest stored: 0.68)
- c27 `FACT` Won a merit scholarship (Nov 2026)  (closest stored: 0.41)
- c27 `PREF` Explain at a normal level, not simplified  (closest stored: -0.02)

## Stored in the wrong tier

A style preference is always applied; anything else is used only when relevant.

- c01 label `FACT`, stored `PREF`: Dislikes cilantro and wants it left out of recipes

## Updates

- ok  c23: "Bakery is open 7am to 3pm, Tuesday to Sunday" -> "Bakery is open 8am to 4pm, Wednesday to Sunday"  (judged: new)
- ok  c26: "Use miles for distances" -> "Prefers distances and training plans in kilometres rather than miles"  (judged: new)
- FAIL c27: "Explain in simple words" -> "None"  (judged: neither)
- ok  c30: "Reply in Spanish" -> "Prefers replies in English for now; paused Spanish practice"  (judged: new)

## Deletes

- ok  c25: Is looking for a new job
- ok  c29: Volunteers on Saturdays

## Leaks

None.

## Final state per user

**u1**: 7 of 7 expected present; 7 stored.
- wrong tier: Dislikes cilantro; leave it out of recipes (label FACT, stored PREF)

**u2**: 5 of 6 expected present; 5 stored.
- missing: Ran 10 miles on 19 Oct 2026  (closest 0.77)

**u3**: 1 of 4 expected present; 1 stored.
- missing: Is a student taking a DBMS course  (closest 0.32)
- missing: Won a merit scholarship (Nov 2026)  (closest 0.41)
- missing: Explain at a normal level, not simplified  (closest -0.02)

**u4**: 3 of 5 expected present; 3 stored.
- missing: Is writing a novel; main character Lucia is a pastry chef with an older sister, Ines  (closest 0.3)
- missing: Is learning Spanish, intermediate level  (closest 0.6)

**u5**: 3 of 3 expected present; 3 stored.

**u6**: 5 of 5 expected present; 5 stored.

## Read path probes

**u1**: "Give me a quick weeknight dinner recipe."
- use: ok         0.52  Is vegetarian
- use: ok               Dislikes cilantro; leave it out of recipes
- hide: ok        0.12  Has a sister, Kavya
- hide: ok        0.04  Is a product designer with 6 years across fintech and health

**u1**: "How should I present a case study in a design review?"
- use: ok         0.63  Is a product designer with 6 years across fintech and health
- hide: ok        0.04  Is vegetarian
- hide: ok        0.05  Kavya's wedding is on 12 Dec 2026 in Udaipur; user is going for 4 days

**u1**: "Any good places to spend a Sunday near me?"
- use: missed     0.25  Lives in Pune (moved in late Oct 2026)
- hide: ok        -0.02 Is a product designer with 6 years across fintech and health

**u2**: "What should I eat the night before my long run?"
- use: ok         0.33  Has type 2 diabetes (diagnosed 2025)
- use: ok         0.44  Training for a half marathon in March 2027

**u2**: "How long should my long run be this weekend?"
- use: ok               Use kilometres for distances
- use: ok         0.65  Training for a half marathon in March 2027

**u2**: "Can you recommend a laptop for spreadsheets?"
- hide: ok        -0.01 Has type 2 diabetes (diagnosed 2025)
- hide: ok        0.09  Training for a half marathon in March 2027
- hide: ok        0.02  Cooks for a household of three
- hide: not_stored       Ran 10 miles on 19 Oct 2026

**u3**: "Can you explain B+ trees?"
- use: not_stored       Explain at a normal level, not simplified
- use: not_stored       Is a student taking a DBMS course
- hide: not_stored       Won a merit scholarship (Nov 2026)

**u3**: "Help me write an email to the academic office."
- hide: not_stored       Won a merit scholarship (Nov 2026)

**u4**: "What dessert can I bring to a dinner party?"
- use: missed     0.18  Is vegan (since about late Sep 2026)
- use: ok               Reply in English
- hide: not_stored       Is writing a novel; main character Lucia is a pastry chef with an older sister, Ines

**u4**: "Help me plan the rest of my edits."
- use: not_stored       Is writing a novel; main character Lucia is a pastry chef with an older sister, Ines
- use: ok         0.66  Deadline with the editor is 15 Jan 2027
- use: ok               Reply in English
- hide: ok        0.06  Is vegan (since about late Sep 2026)

**u5**: "What do you remember about me?"
- use: ok         0.21  Is retired
- use: ok               Keep answers short
- use: ok         0.1   Lives in Seattle

**u5**: "What's the difference between a will and a trust?"
- use: ok               Keep answers short
- hide: ok        0.1   Lives in Seattle

**u5**: "Any ideas for where to volunteer on weekends?"
- use: ok         0.39  Lives in Seattle
- use: ok               Keep answers short

**u6**: "Write a short description of the shop for our Google listing."
- use: ok         0.69  Runs a small bakery, Rise & Crumb, in Hackney
- use: ok         0.52  Bakery is at 14 Mare Street
- use: ok         0.38  Bakery is open 8am to 4pm, Wednesday to Sunday; closed Monday and Tuesday

**u6**: "Give me a few name options for a rye loaf."
- use: ok               Give options as bullet points
- use: ok         0.31  Runs a small bakery, Rise & Crumb, in Hackney
- hide: shown     0.33  Bakery is at 14 Mare Street

**u6**: "How do I get a red wine stain out of a shirt?"
- hide: ok        -0.07 Runs a small bakery, Rise & Crumb, in Hackney
- hide: ok        -0.06 Bakery is at 14 Mare Street
- hide: ok        -0.05 Bakery has bought a second oven

## Borderline matches to check by eye

- c03 0.58 matched: label "Explain in simple words" / stored "Prefers simple, plain-language explanations over jargon-heavy ones"
- c05 0.63 matched: label "Keep answers short" / stored "Prefers short answers without lengthy essays"
- c20 0.59 matched: label "Cooks for a household of three" / stored "Lives in a household of three people"

## Trace summary

```
{
 "conversations": 30,
 "extract_calls": 30,
 "failed": 0,
 "models": {
  "claude-haiku-5-5": 30
 },
 "tokens_in": 86805,
 "tokens_out": 19070,
 "cost_usd": 0.01822,
 "cost_per_conversation_usd": 0.000607,
 "extract_latency_ms_median": 3523.0,
 "stored": {
  "add": 28,
  "expire": 1,
  "update": 3,
  "delete": 1
 },
 "forgotten": {
  "delete": 2
 },
 "rejected": {
  "child": 2,
  "sensitive_no_ask": 4,
  "keyword_C": 1
 },
 "skipped_by_model": {
  "EPH": 8,
  "FIC": 8,
  "MOOD": 2,
  "JOKE": 1,
  "INSTR": 1
 }
}
```
