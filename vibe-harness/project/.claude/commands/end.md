# /end — Deterministic Session Wrap

Close the current session cleanly in under 10 seconds. Do not start new feature work during `/end` (fix only a small defect in what this session just built).

1. **Update Baton & Run All Guards in One Step:**
   ```bash
   python .vibe/vibe.py end --did "<what was verified>" --next "<exact first move next session>" --if-fails "<1-line contingency>"
   ```
   *(Multi-track: include `--track <yours>`. You can also update `--context` / `--add-context` / `--files` via `python .vibe/vibe.py save` first if working context changed.)*
   - **Non-zero exit → STOP.** Fix the reported check failure, secret leak, >800-line hard cap breach, or missing/phantom `docs/CODEBASE_INDEX.md` row, then re-run `vibe.py end`.
2. **Commit & Push Explicitly:**
   - Stage **only** the explicit paths printed by `vibe.py end` (never `git add -A`, never another track's files or baton).
   - Commit as `Session: <summary>` (or `Session (<track>): <summary>`).
   - Push only if `push_policy` in `.vibe/config.json` is `"standing"` or the user asked to push.
3. **Flush `*kbdoc` Lessons in Background (if reported):**
   - If `vibe.py end` reports queued lessons in `.vibe/lessons.jsonl`, spawn the `kb-writer` subagent (or flush to the Knowledge Base clone and run `python .vibe/vibe.py lessons --pop <IDs>`).
4. **Report in 3 Lines:** Accomplished · Next session's first move · Sync/clean-tree status.
   *(If work continues after `/end`, run `vibe.py save` + `vibe.py end` for the delta only and commit `Session followup:`.)*
