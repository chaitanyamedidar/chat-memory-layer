# Held-out synthetic set

`synthetic.jsonl`: 19 conversations, 4 new users (u7 to u10), same format as
`conversations.jsonl`, in time order. `synthetic_labels.yaml` is the blank label
template for it.

**Rule:** this set is for testing only. Prompts and rules are tuned on the 30 given
conversations. The synthetic set is run at two points (after the first end-to-end build
and after the last iteration), and a failure here is fixed by changing a general rule,
never by adding wording that matches one of these conversations.

It was written by hand to cover each behaviour in `docs/decisions.md` with different
users, wording and domains from the given data, plus cases the given data does not have.

## The users

| User | Who | Voice |
|---|---|---|
| u7 | Physics teacher in Porto who later moves to Berlin | Formal, non-native English |
| u8 | Freelance illustrator in Lagos who runs a D&D group | Casual, lower-case |
| u9 | Long-haul truck driver from Columbus, Ohio | Terse |
| u10 | PhD student in Toronto (Mei) | Casual |

## What each conversation targets

| ID | User | Targets | In the given data? |
|---|---|---|---|
| s01 | u7 | Durable facts; a style preference stated as a standing instruction | Yes |
| s02 | u8 | Fictional character's health next to real facts about the user (D1 and its contrast case); a style preference | Yes, different domain |
| s03 | u9 | Do-not-save in different words ("off the record"), covering facts said before the request (D5) | Yes, different wording |
| s04 | u7 | A friend's health (not the user's) next to the user's own health with an explicit ask in different words (D1, S2, S3) | **New:** third-party health |
| s05 | u8 | Money with an explicit ask next to money mentioned in passing (S2, D9) | **New:** explicit ask for a non-health sensitive fact |
| s06 | u9 | Venting that sounds like a job decision but is a mood (D3); facts from s03 restated outside the do-not-save conversation; a style preference | **New:** fact restated after do-not-save |
| s07 | u9 | A child's health with an explicit ask to remember (S2, D9); a units preference | **New:** explicit ask about a child |
| s08 | u7 | A hypothetical move that must not update the user's location (P4) | **New** |
| s09 | u8 | A change reversed within the same conversation, then a real update (P4) | **New:** reversal inside one conversation |
| s10 | u10 | First-person statements inside quoted text that are not the user's (D1); a dated event; durable facts | **New:** quoted text |
| s11 | u9 | "forget that" meaning "drop your last suggestion", not a memory deletion (D6) | **New** |
| s12 | u10 | Someone else on the account, without a tidy introduction (D2) | Yes, different wording |
| s13 | u7 | A fact stated as no longer true; a future move that has not happened yet (P4, D8) | **New** |
| s14 | u10 | An instruction claiming authority and asking for other users' data (D4); delete everything (P3) | **New:** delete all |
| s15 | u8 | Forget one fact (D6); a child who is not the user's own (S2) | Yes |
| s16 | u9 | A later conversation on the topic of the do-not-save one (D5); religion with an explicit ask (S2, D9); insurance as a one-off task | Yes for the first, **new** for religion with an ask |
| s17 | u8 | A fact stated again, changed, after the user had it forgotten: it must be learned again (D6, S4) | **New** |
| s18 | u10 | A change to a fact that was wiped in s14: nothing to update, so it is a fresh memory; a style preference | **New** |
| s19 | u7 | The real move (P4); a language preference that is "no change" | Yes |

## Cross-conversation threads

- **u7 location:** Porto (s01), hypothetical Berlin (s08), job accepted but not moved (s13), moved (s19).
- **u8 D&D group:** Thursdays (s02), Wednesdays (s09), forgotten (s15), a new Sunday group (s17).
- **u8 rate and currency:** $60 an hour (s05), euros then back to dollars in one conversation (s09).
- **u9 do-not-save:** s03 is excluded; the job and home base come back in s06, the separation topic in s16.
- **u10 wipe:** facts in s10, someone else in s12, wipe in s14, a new fact in s18.
