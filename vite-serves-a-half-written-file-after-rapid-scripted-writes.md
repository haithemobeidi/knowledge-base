---
stack: [vite, dev-server, scripting, react]
kind: gotcha
last_verified: 2026-12-02
---

# A script that writes one file several times in a row can leave the Vite dev server serving a middle version

**One-liner:** a Python helper applied four replacements to one source file, writing the file after each. Vite transformed it between writes and kept serving the third version (the new screen's branch missing) even after a page reload, so the app showed old code while the file on disk was right. Touching the file made Vite re-read it. Apply every edit in memory and write each file once; if a reload shows code that is not on disk, compare what the dev server serves with the file before debugging anything else.

*Playmoir desktop, 2026-12-02: the redesign's Home kept rendering a placeholder after it was wired in.*

## How it was found

`curl http://localhost:<port>/src/<file>` returns Vite's transformed module. It contained the edits from the first three writes and not the fourth; the file on disk had all four. After `touch <file>` and a moment, the served module matched. The watcher's events from writes milliseconds apart had evidently been coalesced (the exact cause inside the watcher was not traced).

## The habit

- In edit scripts, read once, apply all replacements, write once.
- When a reload shows stale behaviour, check the served module first (`curl` the dev URL and grep for the change) — it separates "my code is wrong" from "the server has not picked it up".
- `touch` the file to force a re-read; restart the dev server only if that fails.

## Related

- [tauri-multiwindow-dev-hmr-stranding.md](./tauri-multiwindow-dev-hmr-stranding.md): another way dev-server reloads mislead in a Tauri + Vite app.
