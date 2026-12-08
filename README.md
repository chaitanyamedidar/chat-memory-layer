# Memory layer for a chat assistant

A memory layer that learns facts and preferences about a user
from their conversations, uses them in later conversations, lets the user see and delete
them, and updates them when the user changes something.

> **Status: in progress.** Requirements and decisions are done; nothing is built yet.
> This README is a first draft and is rewritten at submission.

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
| Nothing sensitive stored | Mostly. Health, money and religion are stored only when the user explicitly asks. Anything about children is never stored. |
| Use my diabetes in advice | Yes, because that user explicitly asked for it to be remembered. |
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

To be written once the code exists.

## Results

To be written in the final stage: scores on the 30 given conversations and on a held-out
synthetic set, read-path latency, and cost per user per month.
