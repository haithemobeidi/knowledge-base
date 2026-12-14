---
stack: [windows, edge, chromium, testing, privacy]
kind: gotcha
last_verified: 2026-12-13
---

# A fresh headless Edge profile on Windows signs itself into your Microsoft account and syncs your tabs and extensions

**One-liner:** `msedge --headless=new --user-data-dir=<new folder>` is not a clean browser on a Windows machine whose user is signed into Edge: the new profile signs in with the Windows account by itself and syncs the user's open tabs and extensions into it. Launch it InPrivate with sync and extensions off, pick your page target by URL, and delete the folder after.

*Found 2026-11-29 driving headless Edge over the DevTools protocol for screenshots of a design mock (Playmoir, the phone redesign).*

## What happened

A scratch profile folder, created fresh for one screenshot run, listed in `/json` within seconds: a Gmail sign-in page, an extension's welcome page, an `edge://sync-confirmation-dialog/` page and five extension service workers. The user's own Edge was not running. The script also failed: it took the first `page` target, which was no longer the `about:blank` it had opened.

## It happened again

2026-12-01, the same project, a different session: a screenshot harness written from scratch, without searching the KB, launched nine scratch profiles with only `--headless=new --user-data-dir=…`. Every one was signed in, held sync data, and had pulled in 5 to 8 of the user's extensions (15 to 175 MB each). Nothing else had run in them but a local mock page, but the profiles, and any synced-device entry they left, were the user's account data in a temp folder. Before writing any tool harness, grep the KB for the tool's name: this article existed three days before the second incident.

## And a third time

2026-12-13, a different project (LLM Hub, a Tauri app's design mock), a new session: a DevTools harness launched with only `--headless=new --user-data-dir=…` signed in and pulled in the Gmail sign-in page, an extension's welcome page and `edge://sync-confirmation-dialog/`, because the harness was written before searching the KB. Rerun with the flags below, only Edge's built-in **component** extensions appeared: `--disable-extensions` does not hide those, so seeing a few extension service workers is not by itself a sign the fix failed; look for the user's extensions and sync pages. Also: `msedge --headless --screenshot <url>` with no `--user-data-dir` runs in a profile you did not choose; give every run its own scratch folder and the flags.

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

## Using it to test a mock at sizes your screen cannot show (2026-12-06)

A static HTML mock is judged at window sizes the designer's monitor may not have (a 1280 × 672 laptop, a 3440 × 1440 ultrawide, a vertical 1080 × 1920). Start the headless browser with `--remote-debugging-port` (and the flags above), set the viewport through the DevTools protocol (`Emulation.setDeviceMetricsOverride`), and measure with `getBoundingClientRect` and `Page.captureScreenshot` per size. The same CDP channel drives a running WebView2 app (Tauri) to resize its real window and read the DOM; there the window's outer size is about 16 px wider and 9 px taller than the viewport, and the OS clamps heights to the screen.
