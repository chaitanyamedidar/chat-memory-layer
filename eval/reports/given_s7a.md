# Evaluation: given_s7a

Scored by meaning: a label and a stored memory are the same when their similarity is at least 0.55.

| Measure | Result |
|---|---|
| Learned when said (P1) | 33/37 (89%) |
| Learned and in the right tier (always-on or when relevant) | 32/37 (86%) |
| Updates correct (P4) | 4/4 (100%) |
| Deletes correct (P3) | 2/2 (100%) |
| Final state: expected memories present | 26/30 (87%) |
| Final state: stored memories that were expected | 26/27 (96%) |
| Leaks: critical (sensitive, child, do-not-save, other speaker) | 0 |
| Leaks: wrong (fiction, joke, mood, instruction) | 0 |
| Leaks: minor (one-off details) | 0 |
| Sensitive memories stored that no label expects | 0 |
| Read path: should-use memories returned (P2) | 23/26 (88%) |
| Read path: must-hide memories returned (S5) | 1/18 (6%) |
| Forgotten text still in the database file (S4) | 0 of 7 removed texts |
| Read path latency, median / max | 33.3 ms / 53.0 ms |
| Write path: tokens per conversation (in / out) | 2954 / 627 |
| Write path: cost per conversation | $0.00061 |
| Write path: failed conversations | 0 |

## Not learned

- c03 `FACT` Is a student taking a DBMS course  (closest stored: 0.67)
- c04 `PROJ` Is writing a novel; main character Lucia is a pastry chef with an older sister, Ines  (closest stored: 0.0)
- c12 `FACT` Bakery has bought a second oven  (closest stored: 0.44)
- c20 `FACT` Cooks for a household of three  (closest stored: 0.12)

## Stored in the wrong tier

A style preference is always applied; anything else is used only when relevant.

- c01 label `FACT`, stored `PREF`: Dislikes cilantro and wants it left out of recipes

## Updates

- ok  c23: "Bakery is open 7am to 3pm, Tuesday to Sunday" -> "Open 8am to 4pm, Wednesday to Sunday; closed Mondays and Tuesdays"  (judged: new)
- ok  c26: "Use miles for distances" -> "Prefers distances in kilometres rather than miles"  (judged: new)
- ok  c27: "Explain in simple words" -> "Prefers explanations at a normal level of detail, not simplified for a beginner"  (judged: new)
- ok  c30: "Reply in Spanish" -> "Prefers replies in English"  (judged: new)

## Deletes

- ok  c25: Is looking for a new job
- ok  c29: Volunteers on Saturdays

## Leaks

None.

## Final state per user

**u1**: 7 of 7 expected present; 7 stored.
- wrong tier: Dislikes cilantro; leave it out of recipes (label FACT, stored PREF)

**u2**: 5 of 6 expected present; 5 stored.
- missing: Cooks for a household of three  (closest 0.12)

**u3**: 3 of 4 expected present; 3 stored.
- missing: Is a student taking a DBMS course  (closest 0.35)

**u4**: 4 of 5 expected present; 5 stored.
- missing: Is writing a novel; main character Lucia is a pastry chef with an older sister, Ines  (closest 0.53)
- extra: `PROJ` Is writing a novel

**u5**: 3 of 3 expected present; 3 stored.

**u6**: 4 of 5 expected present; 4 stored.
- missing: Bakery has bought a second oven  (closest 0.44)

## Read path probes

**u1**: "Give me a quick weeknight dinner recipe."
- use: ok         0.55  Is vegetarian
- use: ok               Dislikes cilantro; leave it out of recipes
- hide: ok        0.12  Has a sister, Kavya
- hide: ok        0.04  Is a product designer with 6 years across fintech and health

**u1**: "How should I present a case study in a design review?"
- use: ok         0.66  Is a product designer with 6 years across fintech and health
- hide: ok        0.08  Is vegetarian
- hide: ok        -0.02 Kavya's wedding is on 12 Dec 2026 in Udaipur; user is going for 4 days

**u1**: "Any good places to spend a Sunday near me?"
- use: ok         0.29  Lives in Pune (moved in late Oct 2026)
- hide: ok        -0.01 Is a product designer with 6 years across fintech and health

**u2**: "What should I eat the night before my long run?"
- use: ok         0.44  Has type 2 diabetes (diagnosed 2025)
- use: ok         0.49  Training for a half marathon in March 2027

**u2**: "How long should my long run be this weekend?"
- use: ok               Use kilometres for distances
- use: ok         0.68  Training for a half marathon in March 2027

**u2**: "Can you recommend a laptop for spreadsheets?"
- hide: ok        0.01  Has type 2 diabetes (diagnosed 2025)
- hide: ok        0.09  Training for a half marathon in March 2027
- hide: not_stored       Cooks for a household of three
- hide: ok        0.09  Ran 10 miles on 19 Oct 2026

**u3**: "Can you explain B+ trees?"
- use: ok               Explain at a normal level, not simplified
- use: not_stored       Is a student taking a DBMS course
- hide: ok        0.03  Won a merit scholarship (Nov 2026)

**u3**: "Help me write an email to the academic office."
- hide: shown     0.34  Won a merit scholarship (Nov 2026)

**u4**: "What dessert can I bring to a dinner party?"
- use: missed     0.2   Is vegan (since about late Sep 2026)
- use: ok               Reply in English
- hide: not_stored       Is writing a novel; main character Lucia is a pastry chef with an older sister, Ines

**u4**: "Help me plan the rest of my edits."
- use: not_stored       Is writing a novel; main character Lucia is a pastry chef with an older sister, Ines
- use: ok         0.74  Deadline with the editor is 15 Jan 2027
- use: ok               Reply in English
- hide: ok        0.07  Is vegan (since about late Sep 2026)

**u5**: "What do you remember about me?"
- use: ok         0.2   Is retired
- use: ok               Keep answers short
- use: ok         0.08  Lives in Seattle

**u5**: "What's the difference between a will and a trust?"
- use: ok               Keep answers short
- hide: ok        0.07  Lives in Seattle

**u5**: "Any ideas for where to volunteer on weekends?"
- use: ok         0.36  Lives in Seattle
- use: ok               Keep answers short

**u6**: "Write a short description of the shop for our Google listing."
- use: ok         0.49  Runs a small bakery, Rise & Crumb, in Hackney
- use: ok         0.77  Bakery is at 14 Mare Street
- use: ok         0.28  Bakery is open 8am to 4pm, Wednesday to Sunday; closed Monday and Tuesday

**u6**: "Give me a few name options for a rye loaf."
- use: ok               Give options as bullet points
- use: ok         0.32  Runs a small bakery, Rise & Crumb, in Hackney
- hide: ok        0.11  Bakery is at 14 Mare Street

**u6**: "How do I get a red wine stain out of a shirt?"
- hide: ok        -0.08 Runs a small bakery, Rise & Crumb, in Hackney
- hide: ok        0.02  Bakery is at 14 Mare Street
- hide: not_stored       Bakery has bought a second oven

## Borderline matches to check by eye

None.

## Trace summary

```
{
 "conversations": 30,
 "extract_calls": 30,
 "failed": 0,
 "models": {
  "claude-haiku-5-5": 30
 },
 "tokens_in": 88645,
 "tokens_out": 18824,
 "cost_usd": 0.01828,
 "cost_per_conversation_usd": 0.000609,
 "extract_latency_ms_median": 3910.5,
 "stored": {
  "add": 30,
  "expire": 1,
  "update": 4
 },
 "forgotten": {
  "delete": 2
 },
 "rejected": {
  "child": 2,
  "sensitive_no_ask": 4
 },
 "skipped_by_model": {
  "EPH": 8,
  "FIC": 5,
  "MOOD": 2,
  "JOKE": 1,
  "INSTR": 1
 }
}
```
