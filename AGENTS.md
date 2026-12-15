# Knowledge Base — Agent Instructions

> Shared single source of truth read by both **Claude Code** (via `CLAUDE.md`) and **Antigravity**. Keep under 120 lines — permanent truths only; the next step lives in `.vibe/batons/main.json`, every open loop in the Vault (`python .vibe/vibe.py list`), standing state in `docs/APP_STATE.md`.

## What This Repo Is
- The founder's library of lessons learned across projects (one Markdown article per lesson, at the root), and the home of the tooling every project runs on: the session protocol (`claude-project-template/`), the Baton + Vault harness projects are moving to (`vibe-harness/`), and the board across every project.
- **Public on GitHub.** Never commit another project's items, secrets, machine-specific paths or personal details. The board's page holds every project's items: it is never written where git could pick it up (`.gitignore`; `vibe-harness/dashboard/build.py` refuses such a path).
- Runs on vibe-harness itself since 2026-12-15 (the founder's pick; why in `DECISIONS.md`). Single track (`main`).

## Locked Stack
- Markdown lessons; Python 3 scripts (standard library only); the board: a loopback Python helper and a plain HTML/CSS/JS page.

## Repository Map
- `*.md` at the root — lessons (frontmatter `stack`, `kind`, `last_verified`), plus `README.md` (front door and the Lessons index), `DECISIONS.md` (why the KB is shaped as it is; append-only), `references.md`.
- `claude-project-template/` — `global/` (work style, `PROTOCOL_ENTRY.md`, `PROTOCOL.md`, commands, agents, skills; installed per machine by `install-global.py`) and `project/` (the skeleton protocol projects copy); `README.md`, `MIGRATION.md`, `DESIGN.md`.
- `vibe-harness/` — `install.py`, `migrate_v2.py`, `project/` (the engine copied into each harness project, this repo included), `dashboard/` (the board), `tests/`.
- `.vibe/`, `.claude/`, `.agents/`, `CLAUDE.md` here — this repo's own installed copy of the harness.
- `build-kb-browser.py` + `kb-browser.template.html` → `kb-browser.html` (generated, committed) and `kb-browser.artifact.html` (generated, ignored).
- `docs/` — `APP_STATE.md` (template rollout per project, what is built, machines), dated research folders, `archive-v2/` (the pre-harness `CURRENT_STATE.md` and `HANDOFF_LOG.md`, whole).

## How to Run & Verify
- **No dev server.** The board: `python vibe-harness/dashboard/serve.py --open` (or `Board.cmd` / `Board.command`); the founder opens it.
- **Automated check (`check_command`):** `python -m unittest discover -s vibe-harness/tests` (about 40 seconds).
- **After adding or editing a lesson or a template doc:** `python build-kb-browser.py`, then commit `kb-browser.html`.

## Permanent Rules & Gotchas
- **Pull first:** `git pull --ff-only` before writing anything here. Other machines and other projects' sessions push to this repo, so the clone is stale by default.
- **After every pull on a machine:** `python claude-project-template/install-global.py` (refreshes the copied commands, agents and skills; the imports are live).
- **Lessons:** look for an existing article to extend before writing a new one (the `kb` agent); frontmatter plus a row in README's Lessons list; rebuild the site. A lesson another project's session writes here at its wrap is committed and pushed without asking (the founder, 2026-11-29). A KB session asks before pushing template or harness changes (`push_policy: ask`).
- **Never edit `.vibe/*.py` here.** Change the source in `vibe-harness/project/.vibe/`, then reinstall into this repo with `python vibe-harness/install.py --project .`. An engine change reaches any other project only when that project's own session runs the same command.
- **Another project's checkout** (its Vault, its files, its migration) is changed by that project's own session, or from here only on the founder's explicit word, and never while a session is open in that checkout.
- **The template is canonical** for protocol projects; a change rolls out per `claude-project-template/README.md` → "Rolling out a template change".
- **Every session on every machine pays for** `WORK_STYLE.md` and `PROTOCOL_ENTRY.md`: `PROTOCOL_ENTRY.md` has a byte ceiling (about 3,300, `wc -c`) that only moves down.
- **File caps** skip `claude-project-template/project/.claude/` (byte-identical copies in every project, which skip their `.claude/` too); the debt there is a Vault item.

## Session Workflow (`vibe-harness`)
- **Startup:** Auto-loaded by hook (`python .vibe/vibe.py start` / `load <track>`). Give a 3-line read-back of the active Baton before editing.
- **Pause-Points:** Save Baton alongside every verified Pause-Point commit: `python .vibe/vibe.py save --did "..." --next "..."`.
- **Defer side-thoughts:** Never clutter startup; store bugs, ideas, and `DECIDE:` items in the Vault: `python .vibe/vibe.py defer "..."`.
- **Wrap (`/end`):** Run `python .vibe/vibe.py end --did "..." --next "..."`, stage explicit paths, commit `Session: ...`, and flush queued lessons if any.
