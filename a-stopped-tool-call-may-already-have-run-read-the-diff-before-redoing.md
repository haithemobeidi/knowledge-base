---
stack: [claude-code, agents, git]
kind: gotcha
last_verified: 2026-12-11
---

# A stopped tool call may already have run: read the diff before redoing it

**One-liner:** when the user interrupts a tool call, the side effect may already have happened. An edit run through Bash that was stopped mid-flight had already written its change, and the "redo" inserted it a second time. After an interrupted step, check the state first (`git diff` on the file, the remote, the record the call creates) and redo only what is missing.

*Playmoir desktop, 2026-12-08: a scripted file edit, rejected while it ran; the repeat duplicated the block and was caught in review.*

## The rule
Interrupted is not the same as not run. A stop lands between the command finishing and its result reaching the session as easily as before the command starts. Steps that are not idempotent need the check most: appends, inserts, commits, pushes, API calls that create something, messages sent.
