---
stack: [windows, edge, chromium, testing, privacy]
kind: gotcha
last_verified: 2026-11-29
---

# A fresh headless Edge profile on Windows signs itself into your Microsoft account and syncs your tabs and extensions

**One-liner:** `msedge --headless=new --user-data-dir=<new folder>` is not a clean browser on a Windows machine whose user is signed into Edge: the new profile signs in with the Windows account by itself and syncs the user's open tabs and extensions into it. Launch it InPrivate with sync and extensions off, pick your page target by URL, and delete the folder after.

*Found 2026-11-29 driving headless Edge over the DevTools protocol for screenshots of a design mock (Playmoir, the phone redesign).*

## What happened

A scratch profile folder, created fresh for one screenshot run, listed in `/json` within seconds: a Gmail sign-in page, an extension's welcome page, an `edge://sync-confirmation-dialog/` page and five extension service workers. The user's own Edge was not running. The script also failed: it took the first `page` target, which was no longer the `about:blank` it had opened.

## The fix

```js
spawn(msedge, ['--headless=new', '--inprivate', '--no-first-run', '--disable-sync', '--disable-extensions',
  '--disable-features=msImplicitSignin,msEdgeImplicitSignIn',
  `--remote-debugging-port=${port}`, `--user-data-dir=${scratch}`, 'about:blank']);
// pick the target you opened, not the first page
const page = targets.find((t) => t.type === 'page' && t.url === 'about:blank');
// after: kill the process and rm -rf the scratch folder
```

With those flags, the same harness listed only its own page, and the folder held nothing of the user's.

## Why it matters

The scratch folder sat in a temp directory with the user's synced session data in it, and anything the harness did ran inside the user's signed-in browser state. Treat a browser profile as the user's data: never create one that can sign in, and clean it up. If it happens, stop the process (by its PID, never by image name, which can kill the user's own browser), delete the folder, and tell the user.

Related: `film-an-animated-html-page-into-video.md` (another headless Edge harness), `claude-in-chrome-traps.md`.
