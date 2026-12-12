# <Project Name> — Agent Instructions

> Shared single source of truth read by both **Claude Code** (via `CLAUDE.md`) and **Antigravity**. Keep under 120 lines — permanent app truths only; active session state lives in `.vibe/batons/`.

## What This App Is
- <1–2 sentences: what the product does and who it is for>

## Locked Stack
- <Runtime / UI / Backend / Storage>

## Repository Map
- `<folder/>` — <what lives here>

## How to Run & Verify
- **Dev server:** `<command>` *(launched by user unless noted)*
- **Automated check (`check_command`):** `<command>`

## Permanent App Rules & Gotchas
- <App-specific constraints, API contracts, design doc pointers (`docs/...`)>

## Session Workflow (`vibe-harness`)
- **Startup:** Auto-loaded by hook (`python .vibe/vibe.py start` / `load <track>`). Give a 3-line read-back of the active Baton before editing.
- **Pause-Points:** Save Baton alongside every verified Pause-Point commit: `python .vibe/vibe.py save --did "..." --next "..."`.
- **Defer side-thoughts:** Never clutter startup; store bugs, ideas, and `DECIDE:` items in the Vault: `python .vibe/vibe.py defer "..."`.
- **Wrap (`/end`):** Run `python .vibe/vibe.py end --did "..." --next "..."`, stage explicit paths, commit `Session: ...`, and flush queued lessons if any.
