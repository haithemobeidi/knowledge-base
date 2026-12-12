# /end — Session Wrap (vibe-harness)

Close the session cleanly. **No new work during `/end`**: a message that arrives mid-wrap is a note or a question; only a small defect in what this session just built is fixed before the wrap closes.

1. **Vault at the moment, checked once more.** Every loop this session deferred has a Vault item (`vibe defer`), every one it resolved is closed (`vibe done <ID> --reason "..."`). `vibe list --track <yours>` to look. A lesson that would be true in another app is queued (`vibe lesson "..."`) or named `KB: none` in the report.
2. **Update the Baton and run every guard in one step** (`vibe` = `python .vibe/vibe.py`):
   ```bash
   vibe end --track <yours> --status "<green|yellow|red: what was verified, on what>" --did "<the delta this session>" --next "<the first move, with enough context to make it>" --if-fails "<the contingency>" --confirm "<the one thing the next session restates before starting>"
   ```
   It runs the check command, the secret scan, the file caps and the codebase-index check. **Non-zero exit → STOP** and fix what it names (a failing check, a secret, an 800-line file, a missing or phantom index row), then run it again. If It Fails and Confirm are required: they are the two parts handovers most often leave out.
3. **Commit and push explicitly.** Stage only the paths `vibe end` prints, in one command with the commit: never `git add -A`, never another track's files or Baton, nothing left staged, no reset, amend or rebase. `.vibe/vault.jsonl` and `.vibe/lessons.jsonl` are shared: if `git diff` shows another track's rows, commit only your own. Subject `Session (<track>): <summary>` (single track: `Session: ...`). Before pushing, `git log origin/main..HEAD`: name every commit that is not yours, tell any running session whose commits ride along, then push per `push_policy` in `.vibe/config.json` (`standing` = push now; `ask` = ask).
4. **Clean tree.** `git status --porcelain` after the commit: each remaining path is this session's (commit it as `Session followup (<track>): ...`), another track's (leave it, say so), or unknown (ask: commit, stash or discard).
5. **Lessons into the Knowledge Base, by this session** (never a subagent: one writer). `git pull --ff-only` in the KB clone first (stale by default; never merge or force there). For each of your track's queued lessons (`vibe lessons --track <yours>`) and any older than 7 days: check the KB does not already hold it (the `kb` agent answers that), extend an existing article before writing a new one, add new files to its `README.md`, run `python build-kb-browser.py`, commit explicit paths and push. Then `vibe lessons --pop <IDs>` here and commit that as `Session followup (<track>): lessons written to the KB`.
6. **Report:** what was done · the next session's first move · what to watch (another track's files left, others' commits pushed) · the Vault count line · KB articles written (or none) · sync and clean-tree status.

Work after a completed `/end` closes with a mini-wrap: `vibe save` (and `vibe end` for the delta only), one `Session followup (<track>):` commit, push, clean tree. Never a second full re-summary.
