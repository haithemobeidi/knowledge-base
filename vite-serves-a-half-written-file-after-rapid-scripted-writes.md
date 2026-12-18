---
stack: [vite, dev-server, scripting, react]
kind: gotcha
last_verified: 2026-12-17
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

## More ways a live edit misleads (Playmoir desktop, 2026-12-03 to 12-05)

- **The served module can be EMPTY, not just old.** A single Python `open(path, 'w').write(...)` on a .tsx left Vite serving a module that held only its sourcemap line, while disk was right; the lazily loaded chunk failed with "does not provide an export named" and the app fell back to its old UI. Hypothesis (unproven): `'w'` truncates first, the watcher read the empty file and missed the write that followed. Same cure: compare the served module with disk, then `touch` the file. A CSS file edited the same way minutes earlier was picked up, so new styles over a stale component produced a layout matching neither version.
- **Add the export before the import.** A consumer saved importing a name its sibling did not export yet broke the lazy chunk until a reload. Save the provider first, or both in one write.
- **Adding hooks to a component that is on screen breaks it until a reload.** Fast refresh keeps the mounted component's state, so a new `useState`, a hook moved, or a dependency array that grew (`[limit]` added to `[refreshKey]`) logs "React has detected a change in the order of Hooks" or "The final argument passed to useEffect changed size between renders", and the error boundary can leave a gray screen. It is the reload, not the code: a fresh load runs clean. Reload the page (over CDP, `Page.reload`) before testing such a change, and say so in the tester's brief.

- **After thousands of files appear inside the project, a later edit can go unseen.** A scratch copy and its compile output (about 6,600 files) were created in a folder inside the repo; afterwards Vite kept serving an older copy of a component edited since, and a headless test passed against it. `touch` made it re-read. Cause not proven (the watcher's queue, most likely). Keep bulk output outside the project, and before trusting any test of a dev page, grep the served module for an identifier from the edit (Playmoir, 2026-12-17).

## Related

- [tauri-multiwindow-dev-hmr-stranding.md](./tauri-multiwindow-dev-hmr-stranding.md): another way dev-server reloads mislead in a Tauri + Vite app.
