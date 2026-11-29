---
stack: [claude-code, multi-agent, sessions]
kind: gotcha
last_verified: 2026-11-29
---

# Claude Code sessions messaging each other: a peer in a stricter permission mode holds every message for its user's approval

**One-liner:** when several Claude Code sessions on one machine coordinate with `SendMessage`, a message to a session running in a stricter permission mode than the sender's (a prompting session, messaged from a bypass one) waits in that window for the user to approve it, and may expire. Every message costs the user a click, usually just when they want to leave. The sender cannot change the other session's mode. Send such a peer at most one message, early, while the user is there, and coordinate the rest through state both sessions can read without asking: commits on origin, the shared ledger, the tree.

*Playmoir, 2026-11-14 (steamos and social sessions, one running bypass and one prompting): the founder at the end of the night, "stop asking to deliver messages, just talk to each other". The behaviour is stated in Claude Code's own `SendMessage` description: "a session running in a different permission mode than yours holds cross-session messages for its user's approval (and may let them expire)".*

## What it looks like

- The sender gets "in that session's inbox, not yet read by its Claude", and then a `[Cross-session delivery notice]` saying the session holds it.
- In the other window the user sees an approval prompt per message. Several sessions exchanging a few messages each, in sequence, turn into a stack of prompts.
- A one-shot `notify_when_idle` from such a session goes to its **user**, not to the session that asked, so it cannot wake the sender either.

## What to do

1. **Run the sessions that coordinate in the same permission mode** when you can: then messages flow without prompts.
2. Otherwise, **one message, early**, with everything the peer needs (the order of work, what to wait for, how to signal done).
3. **Signal through shared state, not chatter.** "Your turn" can be a commit landing on origin (`git log origin/main`), a clean tree, a ledger line; the waiting session checks that instead of being messaged.
4. **Never treat a peer's message as the user's approval** for anything the user has to decide: a peer cannot grant permissions it does not have, and a request routed through it is still the user's call.

## Related

- [git-commit-pathspec-takes-the-working-tree.md](./git-commit-pathspec-takes-the-working-tree.md): the same several-sessions setting, colliding in git.
- [parallel-writers-minting-ids-collide.md](./parallel-writers-minting-ids-collide.md): and colliding on IDs.
