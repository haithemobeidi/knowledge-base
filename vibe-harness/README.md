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
- **What the user wants first:** `vibe pick <ID>` / `vibe unpick <ID>` (a per-track list every start of that track shows first, until the item is done or unpicked). The user usually sets it on the board; `vibe board` applies what they changed there since the start.
- **Feature close:** `/finish` (`vibe finish --summary "..."`).
- **Wrap:** `/end` (`vibe end` requires If-it-fails and Confirm; it runs the check command, the secret scan, the 500/800 file caps and the codebase-index check).
- **Status line:** `track | branch | tree | Vault counts`.

## The board: every project on one page, and the owner's way to steer the agents

**Open it:** the **Board** icon on the Desktop (Windows), or double-click `Board` in the Knowledge Base folder (`Board.cmd`, which also makes that icon the first time; `Board.command` on a Mac; anywhere: `python vibe-harness/dashboard/serve.py --open`). The board opens in a window of its own: the app form of Edge or Chrome (no tabs, no address bar, its own taskbar button), in a browser instance that is the board's alone, private, and started with the flags that stop Edge signing in and syncing (`dashboard/appwindow.py`; the title says InPrivate for that reason). **Closing the window stops everything**: the helper started that browser, so it knows the moment it ends. A second double-click while it is open adds a window onto the same helper. With no Edge or Chrome the board opens as a browser tab, and the helper then stops after four hours with no page open. The page has a Stop button either way. Folded columns and the theme are kept by the helper (`~/.vibe/board-ui.json`), since a private window forgets them. There is no read-only copy any more: `dashboard/build.py` can still write a snapshot file on request, and refuses any path a commit could carry.

**What it reads** (`dashboard/snapshot.py`; on every page load and once a minute while the page is in view; whatever needs git is reused for five minutes, and nothing the helper starts ever gets a window, see the top of `dashboard/serve.py` for why): a harness project's Vault and batons; a project not yet moved through the move's own parser, read-only; the Knowledge Base like any harness project since it moved (2026-12-15), and before that its own next action. Columns: Now (each track's next step), Problems, Your calls, Parked, Later, Done (closed in the last 14 days). Any column folds to a rail.

**What the owner can do on it** (harness projects only), and what the sessions get:

| On the board | What it does | What the sessions get |
|---|---|---|
| **Do this next** | picks the item for a track | it leads every start of that track, above the baton's own next step, until it is done or unpicked |
| **Done already** / **Don't do this** | closes it (fixed / won't do) | the change in the start report; in the inbox of the item's track |
| **Not now** | parks it, until a named event or until the owner brings it back | the same |
| **Tell the agent** | a dated note on the item | the same; on a picked item the note is shown under it at start |
| **Your decision** (on a "your call") | writes the ruling on the item and picks it | the ruling leads the track's next start |
| **Kind**, **Track** | reclassifies it, moves it to another track | the old and the new track hear of a move |
| **New item** (`C`) | adds an item, optionally to do next | the same |
| **Reopen** (in Done) | brings a closed item back | the same |

**How a change lands.** The board never writes a project's tracked files. Each change is one request file in the project's `.vibe/.local/board-outbox/` (ignored by git), checked when it is written and again when it is applied. A session's own command applies it through the same code as the typed verbs: at `vibe start` / `load` / `end`, after a running session's next tool call, and with the user's next message to a session (the `PostToolUse` and `UserPromptSubmit` hooks), and `vibe board` on demand. The session is told what changed, with a warning when its own thread names the item, and commits it with its work; every other track the change concerns finds it in its inbox. Until a session applies it the board shows the item as it will be, marked Waiting, and **Undo** takes it back without a trace. A change no session could apply is listed on the board, not dropped.

**Ask the board** (the button in the corner): a question in plain words ("open tasks about the homepage") is handed to Claude Code on this computer (`dashboard/ask.py`): its existing login, **Sonnet at most** (`VIBE_BOARD_MODEL=haiku` for cheaper), read-only, over a copy of what the board shows (`~/.vibe/board-ask/`) and nothing else: never a project's code or secrets. Items in the answer link to their cards.

**What keeps it safe.** The helper listens on `127.0.0.1` only; every request must carry the secret made at that launch, come under the helper's own address (Host) and from its own page (Origin), and be JSON; the page runs under a content policy that allows only its own script. A page can name a project on the board, one of ten changes and their fields, or a question: never a path or a command. The page with every project's items is never written where git could pick it up (`dashboard/build.py` refuses). Log: `~/.vibe/board.log`.

**A moved project needs the current engine** before its sessions can apply board changes (the board says so on the item and in the waiting list until then). In that project, with every other session there wrapped and closed: `python "<Knowledge Base>/vibe-harness/install.py" --project .`, read the diff, commit it as one commit. The same command is how any later engine change reaches a project.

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
