---
name: vibe-end
description: Wrap up the development session cleanly when the user says `/end`, "wrap up", or "end session" in a `.vibe/` project.
---

# End Session (`vibe-harness`)

1. Update working context/files if needed (`python .vibe/vibe.py save ...`), then run all safety guards and stamp the Baton:
   `python .vibe/vibe.py end --did "<what was verified>" --next "<exact first move next session>" --if-fails "<1-line contingency>"`
   *(Multi-track: include `--track <yours>`.)* Stop and fix any reported check, secret, >800-line cap, or `CODEBASE_INDEX.md` failure.
2. Stage **only** the explicit paths printed by `vibe.py end` (never `git add -A`, never another track's files), commit `Session: <summary>` (`Session (<track>): <summary>`), and push per `push_policy`.
3. If queued `*kbdoc` lessons are reported, delegate flushing `.vibe/lessons.jsonl` into the Knowledge Base to a background subagent.
4. Give a 3-line wrap summary (accomplished, next first move, sync/tree status).
