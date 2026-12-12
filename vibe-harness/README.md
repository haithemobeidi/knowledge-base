# `vibe-harness` — "Baton + Vault" session harness (Claude Code + Antigravity)

A small-start session harness for solo projects, single-track or multi-track, that works the same in **Claude Code** and **Antigravity (Gemini)**. Built by Gemini on 2026-12-03 (`docs/vibe-harness-2026-12-03/PLAN.md`), then merged with `claude-project-template`'s protocol on 2026-12-11 (Checkpoint D-124) under one rule: **every word stays on disk; only what loads at start changes.**

## What loads, and what waits

1. **The Baton** (`.vibe/batons/<track>.json`, loaded at start and after compaction): the active thread, its working context, and the last handoff whole: Status, what was done, the next step, If it fails, Confirm. Overwritten in place at each pause-point, so it never grows a narrative.
2. **The session rules card** (`.vibe/RULES.md`, about 2,900 chars, its own hook string at start and after compaction): the rules a session must apply without running a command. It replaces the template's 27,600-char `PROTOCOL.md` in a harness repo.
3. **One Vault count line** at start ("7 bugs, 1 your call, 10 tasks, 27 parked (1 your call)"), no titles, so known problems never vanish and old side items never hijack the start.
4. **Each track's own rules doc**, when `tracks[].rules` in `.vibe/config.json` names one: loaded whole, only in that track's sessions.
5. **Never loaded, read on demand:** the Vault (`.vibe/vault.jsonl`: every open loop whole; `vibe list`, `vibe show <ID>`), `AGENTS.md` (`CLAUDE.md` is `@AGENTS.md`, so both tools read one file), `docs/APP_STATE.md` (shipped versions, build status, shared facts), `DECISIONS.md`, `ROADMAP.md`, `docs/CODEBASE_INDEX.md`.

Measured on a copy of Playmoir (five tracks, 2026-12-11): a desktop session's start went from about 32,400 chars of hook text plus a 20,185-char track load to 2,312 + 2,883 + 3,553, with all 117 open ledger items (259,946 chars) carried over whole.

## Commands

```bash
# A throwaway Git sandbox to try it in:
python vibe-harness/install.py --sandbox "<dir>"

# Move a v1/v2 project over. The dry run writes nothing; --apply archives the old docs and
# scripts into docs/archive-v2/ (zero bytes deleted). Commit it as ONE commit, so one
# `git revert` undoes it. Never with another session open in that checkout.
python vibe-harness/install.py --migrate "<repo>"
python vibe-harness/install.py --migrate "<repo>" --apply

# A brand-new project:
python vibe-harness/install.py --project "<repo>" --name "MyApp" [--tracks "desktop:D:apps/desktop/,android:M:platforms/android/"]   # tracks split by a comma; a track's several paths by a semicolon

# Antigravity only: mirror the template's work style into ~/.gemini/config/AGENTS.md
# (Claude Code already imports it through claude-project-template/install-global.py).
python vibe-harness/install.py --global [--check]
```

## Inside a harness repo (`vibe` = `python .vibe/vibe.py`)

- **Start:** automatic (the hook). Several tracks: name the track, then `vibe load <track>`. Never type `/start` when the hook ran.
- **At the moment:** `vibe defer "<title>" --kind bug|task|idea|decide [--until "<event>"]`; `vibe done <ID> --reason "..."`; `vibe park <ID> --until "..."`; `vibe show <ID>` reads one item whole; `vibe lesson "..."` queues a `*kbdoc` lesson.
- **At each verified pause-point commit:** `vibe save --did "..." --next "..." --if-fails "..." --confirm "..."`.
- **Cross-track:** `vibe ping <track> "..."` (lands in that track's Baton inbox).
- **Feature close:** `/finish` (`vibe finish --summary "..."`).
- **Wrap:** `/end` (`vibe end` requires If-it-fails and Confirm; it runs the check command, the secret scan, the 500/800 file caps and the codebase-index check).
- **Status line:** `track | branch | tree | Vault counts`.

## Moving a project over: the per-project steps the script cannot do

1. Every session in that checkout wrapped and closed; a clean tree.
2. Run the migration, then read the start (`vibe start`, `vibe load <track>`) for each track: stale pointers to the old scripts in a NEXT ACTION line get rewritten with `vibe save`.
3. Give the open problems their kind (`bug`), so the count line separates them.
4. Slim `AGENTS.md` by moving, never deleting: a track's own section moves to `docs/tracks/<track>.md`, named as `tracks[].rules`, so only that track loads it; standing facts go where the work that needs them reads them.
5. Commit as one migration commit, push, and measure a fresh session with `/context`.

## Setting up another machine

Once a project has moved to the harness, every other machine that works on it needs this, once (for Playmoir: the ARM laptop, the Linux laptop, the Mac).

1. **Update the Knowledge Base and reinstall the global layer.** In the Knowledge Base clone (its path differs per machine; the project's `AGENTS.md` → "Where things live" lists them):
   ```bash
   git pull --ff-only
   python claude-project-template/install-global.py
   ```
   This teaches the global `/start` and `/end` to hand over to a harness repo's own commands. Restart any Claude Code session that was open.
2. **Update the project.** In the project folder: `git pull --ff-only`. The harness lives inside the repo, so nothing else installs. Open a fresh session and name the track: the start shows that track's baton, the rules card and the Vault count line.
3. **Optional: switch off the connectors the project never uses** (about 14.8k tokens a session on the Windows desktop). In the project's `.claude/settings.local.json` (gitignored, so it is per machine), add these three lines beside whatever is already there; if the file does not exist, create it with just these inside `{ }`:
   ```json
   "enableArtifact": false,
   "disableClaudeAiConnectors": true,
   "syncClaudeAiSkills": false
   ```
   To undo, delete the three lines. Claude in Chrome stays available either way.
4. **Optional, where Antigravity runs:** `python vibe-harness/install.py --global` (mirrors the work style into `~/.gemini/config/AGENTS.md`).

**Check it worked:** run `/context` first in a fresh session. The project's file shows as `AGENTS.md` (not a long `CLAUDE.md`), and no "Session protocol rules — part 1 of 4" arrives at start.
