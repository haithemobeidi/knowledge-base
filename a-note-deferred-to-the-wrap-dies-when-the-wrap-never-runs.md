---
stack: [claude-code, process, session-protocol, handoff]
kind: gotcha
last_verified: 2026-11-29
---

# A request "recorded at my wrap" dies when the wrap never runs, and the next session reads the loss as stale docs

**One-liner:** an AI session that answers a late request with "I'll record that in the ledger as part of my wrap" loses it if the wrap never runs: the user clears or closes the window, and everything the session meant to write goes with it. Write the record in the same turn the request lands. On the receiving side, commits on a track's own paths that are newer than its newest handoff entry mean that session never wrapped: say so, and read the tail of its transcript before restating any next action.

*Playmoir, desktop track, 2026-11-29. The founder cleared the window of the session that released desktop 1.9.0 before its `/end` ran, so a redesign mock request, an in-app changelog request, the handoff, the release tag's push and the session's queued lessons all vanished, and the next `/start` had nothing to load. That next session saw the sign (the docs said 1.8.0, HEAD said 1.9.0) and called it stale docs.*

## Why "at my wrap" fails

A wrap is the one step a session cannot guarantee it will reach. The user decides when the window closes, and a long release session is exactly the one most likely to be cut off at the end. Anything held in the conversation for "the wrap" exists only in that conversation.

**Rule (moment of event):** a request, a ruling, a deferred task or a lesson goes into its durable file (the ledger, the lessons queue, DECISIONS) in the same turn it arises. The wrap reconciles; it is never the first write.

## The sign on the receiving side

The next session reads the handoff and the state docs, and they look complete, because nothing in them is wrong, only old. What gives the gap away:

- commits on a track's owned paths newer than that track's newest handoff entry;
- a version, tag or release in git that the state docs do not mention (here 1.9.0 in HEAD, 1.8.0 in the docs).

When either shows: say "this track's last session did not wrap", and read the end of its transcript (Claude Code keeps them as `~/.claude/projects/<project>/*.jsonl`, newest last modified first) before restating any next action. That is where the lost requests are.

A start script can make the check mechanical: per track, compare the newest commit on its owned paths with its newest handoff header, and print "N commits since the last handoff, probably never wrapped". Report it; do not block on it.

## Related

- [handoff-for-a-reader-with-no-memory.md](./handoff-for-a-reader-with-no-memory.md): what the handoff has to carry when it does get written.
- [parallel-writers-minting-ids-collide.md](./parallel-writers-minting-ids-collide.md): the same several-sessions setting.
