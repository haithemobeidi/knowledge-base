---
stack: [windows, tooling, ai-agents, rust, tauri]
kind: practice
last_verified: 2026-12-18
---

# Keep scratch work out of %TEMP%, and bulk build output out of the project

**One-liner:** a scratch copy of an app's Rust side, kept in `%TEMP%` so the running dev app would not rebuild on every save, vanished mid-session along with every other folder there (something cleaned the temp directory); moved into the project, its 6,600-file compile output showed up in the founder's editor as "4k changed files" and, most likely, left the dev server's watcher serving a stale component. Small scripts go in a git-ignored folder inside the project; a copy you compile, and its build output, go in a folder of your own outside it (`%LOCALAPPDATA%\<app>-scratch`), never in `%TEMP%`.

*Playmoir desktop, 2026-12-17 and 18.*

## Why a scratch copy at all

A Tauri dev app (`tauri dev`) rebuilds and restarts the moment a Rust file under `src-tauri` changes, and the restarted window comes to the front. Over a user who is typing or playing, each save is an interruption. So the Rust is written and `cargo check`ed in a copy, with its own `CARGO_TARGET_DIR`, and the finished files are copied into the repo in one go: one rebuild, when the user has said the screen is free.

## Where it can live

- **Not `%TEMP%`.** Anything there can be cleared without notice (a disk cleanup, another tool, another session cleaning its own leftovers). Everything in it went at once, mid-task: the reviewed version of two Rust files and the test scripts. Nothing was lost only because every edit was still in the session's history to redo.
- **Not inside the project, for bulk output.** `.git/info/exclude` hides a folder from git, but not from the editor's file counts or the dev server's watcher. A compile's thousands of files there alarmed the user and preceded the dev server serving an old copy of an edited file.
- **Inside the project, git-ignored, for small things:** the test scripts and rigs (a handful of files), so they survive and are easy to find.
- **A folder of your own under the user's profile, outside the project, for the compile copy:** `%LOCALAPPDATA%\<app>-scratch\repo` and its `target`. Delete the target when it has served.

## Related

- [vite-serves-a-half-written-file-after-rapid-scripted-writes.md](./vite-serves-a-half-written-file-after-rapid-scripted-writes.md): the stale served module.
- [headless-edge-scratch-profile-syncs-your-account.md](./headless-edge-scratch-profile-syncs-your-account.md): another kind of scratch folder that bit, and how its launch must look.
