# `vibe-harness` — Clean-Slate "Baton + Vault" Harness (Claude Code + Antigravity)

A lightweight, zero-drift multi-session harness built for large solo vibe-coded projects (single-track and multi-track). Works identically in **Claude Code** and **Antigravity (Gemini)**.

## Why This Replaces Prose State Docs

1. **The Baton (`.vibe/batons/<track>.json` — ~1.5KB, loaded at start):**
   Carries *only* your active thread, temporary working context not yet in permanent docs, last verified step, exact next step, contingency, active files (plus optional `--doc` spec snippet), and cross-track 1-line pings. Overwritten in place — never bloats, never triggers character-budget surgery, and never causes git merge conflicts between parallel tracks.
2. **The Vault (`.vibe/vault.jsonl` — 0 startup tokens):**
   Holds deferred tasks, bugs, ideas, parked items (`--until`), and unrelated `DECIDE:` calls (`D-110`, etc.). **Never injected at session start** unless explicitly marked `--blocker` on the active thread. Surfaced when finishing a feature (`/finish`) or querying `/queue`.
3. **Permanent Docs (`AGENTS.md` + `CLAUDE.md` `@AGENTS.md`):**
   One <120-line app file read by both Claude Code and Antigravity. `DECISIONS.md`, `ROADMAP.md`, design guidelines, and `CODEBASE_INDEX.md` stay on disk and are read on demand.

---

## Quick Commands

```bash
# 1. Create a zero-risk real Git test sandbox (ready for Claude Code or Antigravity):
python vibe-harness/install.py --sandbox "C:/Users/haith/Documents/Vibe Projects/_vibe-test-sandbox"

# 2. Preview migrating an existing v1/v2 project (non-destructive dry run):
python vibe-harness/install.py --migrate "<path-to-repo>"

# 3. Apply migration (archives v1/v2 docs & scripts into docs/archive-v2/, zero bytes deleted):
python vibe-harness/install.py --migrate "<path-to-repo>" --apply

# 4. Bootstrap a brand-new project:
python vibe-harness/install.py --project "<path-to-repo>" --name "MyApp"

# 5. Optional: Install slim global WORK_STYLE (~3KB) + subagents for Claude Code & Antigravity:
python vibe-harness/install.py --global
```

## Daily Session Lifecycle (Inside Any `.vibe/` Repo)

- **Start:** Automatic via `SessionStart` hook in both Claude Code and Antigravity (or `/start`). Multi-track repos run `python .vibe/vibe.py load <track>`. Unwrapped commits from a closed terminal are flagged automatically at Line 1.
- **Pause-Point Save:** Alongside each verified Pause-Point commit:
  `python .vibe/vibe.py save --did "..." --next "..." --add-context "..."` *(re-injected automatically after compaction!)*
- **Defer Side-Thoughts:** `python .vibe/vibe.py defer "DECIDE: ..."` *(stays in Vault, out of startup)*.
- **Cross-Track Alert:** `python .vibe/vibe.py ping android "Server /v2/sync added device_tz"`.
- **Finish Feature:** `/finish` (`python .vibe/vibe.py finish --summary "..."`) clears temporary context and lists open Vault items to pick next work.
- **End Session:** `/end` (`python .vibe/vibe.py end --did "..." --next "..."`) runs build check (reusing fingerprinted receipt if unchanged), secret scan, 500/800 file-cap check, and bidirectional `CODEBASE_INDEX.md` check in seconds.
