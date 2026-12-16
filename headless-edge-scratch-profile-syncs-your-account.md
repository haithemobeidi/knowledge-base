---
stack: [windows, edge, chromium, testing, privacy]
kind: gotcha
last_verified: 2026-12-14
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

## A fourth time, and this time through the tester agent

2026-12-14, Playmoir again. One long session sent a tester subagent to screenshot a mock eleven times. The first brief named the ports to avoid and how to stop processes, and said "throwaway profile"; it did not name the flags. That tester wrote a harness with only `--headless=new --user-data-dir=…`, and every later brief said "copy the last run's scripts", so the unsafe launch line was copied forward into all eleven runs. The main session then ran a one-shot `--dump-dom` itself the same way, and queued a lesson recommending it, before grepping this article. Left in the temp folder: twelve profiles, about 4.6 GB, eleven of them holding six or seven of the user's extensions and sync data. Found only at the wrap, when the lesson was being written and this file came up in the search. A count of the same machine's temp folder (`find <temp> -type d -name "Sync Data"`) showed 132 more such folders from two weeks of sessions.

What that adds:

- **A brief that says "scratch profile" is asking for this.** The flags go in the tester's standing rules (they are in `claude-project-template/global/agents/tester.md` since this date), and a brief that launches a browser names this article.
- **"Copy the last run's script" copies its faults.** Read the launch line of a harness before reusing it.
- **Audit and clean:** `find <temp> -type d -name "Sync Data"` lists every profile that synced. Stop nothing by name; delete each folder by its full literal path once no process uses it, and tell the user what was there.
- **A lesson about a tool is checked against the KB before it is queued**, not when it is written up.

## A fifth time, typed inline

2026-12-16, LLM Hub again: a session launched Edge twice with only `--headless=new --user-data-dir=…`, once to see whether `--dump-dom` can read a JavaScript-built page and once to test a dialog. It had grepped the KB that day for another subject, not for this tool, and met this article at the wrap, while checking its own lessons. Both profiles were already deleted, so whether they signed in can't be known. What that adds: a one-line launch typed into a shell is a harness too, and a session-level reminder (the project's memory) reaches the moment of typing where an article does not.

## The one-command form, for "what does a fresh visitor see"

A static page's default state needs no DevTools port and no test agent. Proven 2026-12-14 with the flags below: the same DOM as the unsafe run, and a 17 MB profile with no extensions and no signed-in account.

```bash
msedge --headless=new --inprivate --no-first-run --disable-sync --disable-extensions \
  --disable-features=msImplicitSignin,msEdgeImplicitSignIn \
  --user-data-dir="C:/…/scratch/prof" --window-size=1960,1100 --virtual-time-budget=6000 \
  --dump-dom "file:///C:/…/page.html" > dom.html        # scripts run, timers and animation frames advance, then the finished DOM is printed
# the same line with --screenshot="C:/…/shot.png" in place of --dump-dom gives a picture to look at
```

Grep `dom.html` for what must be there (a class, a painted element's count). `--virtual-time-budget` is what lets `requestAnimationFrame` and timers finish before the dump. It proves a default state only: anything that needs a click still needs a driven browser. Delete the profile folder after.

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
