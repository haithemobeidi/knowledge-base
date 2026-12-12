# /start — Load Active Baton

Normally automatic via the `SessionStart` hook. Run manually if the hook did not fire or to switch/reload tracks:

1. Run `python .vibe/vibe.py start` (or `python .vibe/vibe.py load <track>` in a multi-track repo once the track is known).
2. If `UNWRAPPED WORK DETECTED` appears at the top, inspect those commits (`git show <sha>`) before trusting `Next Step`.
3. Give a **3-line read-back** — (1) active thread + key working context, (2) exact next move + what would make it wrong, (3) sync & working-tree status — and wait for confirmation if anything is ambiguous. Do **not** load `.vibe/vault.jsonl` unless the active thread is empty.
