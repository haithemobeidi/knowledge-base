---
name: vibe-start
description: Load or reload the active track Baton in a `.vibe/` project when starting a session or switching tracks.
---

# Start or Reload Active Baton

1. Run `python .vibe/vibe.py start` (or `python .vibe/vibe.py load <track>` in a multi-track repo).
2. If `UNWRAPPED WORK DETECTED` appears, inspect those commits (`git show <sha>`) before trusting `Next Step`.
3. Give a 3-line read-back (active thread + key context, exact next move + what would make it wrong, sync/tree health). Do not read `.vibe/vault.jsonl` unless no active thread is set.
