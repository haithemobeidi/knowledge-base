---
stack: [tauri, webview2, chrome-devtools-protocol, testing, windows]
kind: technique
last_verified: 2026-12-19
---

# Testing a window a global hotkey opens: real OS keys, guarded by the window's own focus, and a timeout on every debug-port read

**One-liner:** A global hotkey can't be pressed over the debug port, so the test must inject real OS key presses on a screen someone is using. Send every key other than the hotkey only after the window under test reports, at that very moment, that it holds the keyboard; run one long-lived key helper started before anything is on screen; and put a timeout on every debug-port read, because a read from a window that has been destroyed never answers.

*Playmoir desktop, 2026-12-19: a Spotlight-style search window (Tauri 2, WebView2, Windows 11) that Ctrl+Shift+K opens over whatever app is in front. The first run stalled for five minutes with the owner waiting hands-off. The rewritten run passed 13 of 13.*

## Why the debug port alone isn't enough

`Input.dispatchKeyEvent` delivers a key to one page. A hotkey registered with the OS (`RegisterHotKey`, here through `tauri-plugin-global-shortcut`) is matched by Windows before any page sees it, so a key event sent to a page never triggers it. The press has to come from the OS: `keybd_event` or `SendInput` from user32. Those go to whatever window is in front, which is the whole risk.

## Rule 1: the hotkey is the only key sent blind

Windows swallows a registered hotkey, so pressing it reaches no other app. Every other key (letters, Enter, Esc, arrows) lands in the foreground window, whichever that is. If the window under test failed to take the keyboard, or lost it a second ago, "final" and Enter go into the owner's chat box.

So before each such key, ask the window's own page over the debug port, and send only on a yes:

```js
const holds = (s) => !!s && s.phase === 'in' && s.focus && s.active === 'Search';
// s is read from the page right now: document.hasFocus(), the active element's label, the window's phase
async function keyIfHeld(page, cmd) { if (!holds(await page.run(STATE))) return false; await os(cmd); return true; }
```

A check taken at the start of a step is stale by the time a capture and a process start have passed. The first version of this harness checked once, then took two screenshots, then typed. When the window can't be trusted to hold the keyboard, close it with the hotkey again (the toggle), never with Esc.

The one mouse click of the run was aimed inside the test window's own rectangle (its position read from the page), and the pointer was put back afterwards.

## Rule 2: one key helper, started before anything is on screen

Spawning a process per key press (PowerShell compiling a small C# shim each time) costs half a second or more per key and creates a process while the window under test is up. Start ONE helper before the first press and feed it a command per line on stdin; it answers `ok` or `err` on stdout.

```js
const helper = spawn('powershell', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'keys.ps1'], { windowsHide: true, stdio: ['pipe', 'pipe', 'inherit'] });
// wait for its "ready" line, then: helper.stdin.write('hotkey\n'), 'type final\n', 'key 27\n', 'click 1320 614\n'
```

The helper calls `SetProcessDPIAware()` first, so its screen coordinates are physical pixels and match `screenX * devicePixelRatio` from the page. It started in about 300 ms. End it by its own `quit` command; never kill by process name.

## Rule 3: every debug-port read gets a timeout

A `Runtime.evaluate` sent to a page whose window is then destroyed got no reply and no error, so the `await` on it hung. The first run sat for five minutes on exactly that, because the owner closed the search box between two reads. Whether the socket's close event fires in that case was not checked (the first harness did not listen for it), so handle both: reject on close, and time out regardless.

```js
const within = (p, ms, what) => Promise.race([p, new Promise((_, j) => setTimeout(() => j(new Error(`${what}: no answer in ${ms} ms`)), ms))]);
ws.onclose = () => { for (const w of waits.values()) w.j(new Error('the window went away')); waits.clear(); };
const send = (method, params) => within(new Promise((r, j) => { /* store r and j by id, ws.send */ }), 4000, method);
```

Treat "no answer" as "the window is not there" and let the step fail with that as its evidence.

## Rule 4: have the window say why it closed

A window that closes itself takes its console with it, so "it went away" has no cause attached. Inject a small recorder when the window opens and write to storage another window of the same app can read (every window of one WebView2 app shares `localStorage`):

```js
const log = (m) => { const a = JSON.parse(localStorage.getItem('trace') || '[]'); a.push((Date.now() - t0) + ' ' + m); localStorage.setItem('trace', JSON.stringify(a)); };
window.addEventListener('blur', () => log('lost the keyboard'));
window.addEventListener('keydown', (e) => log('key ' + (e.key.length === 1 ? 'a letter' : e.key)), true);
window.addEventListener('pointerdown', (e) => log('click on ' + e.target.className), true);
new MutationObserver(() => log('phase ' + root.dataset.phase)).observe(root, { attributes: true, attributeFilter: ['data-phase'] });
```

After the window is gone, the main window reads the trace. It turned "closed, cause unknown" into `key Escape`, then `phase out`, then `lost the keyboard`: evidence that Esc closed it, with the blur arriving only as the window left. Log letters as "a letter", never the key itself, when the screen is someone's own.

## Screen captures on someone's screen

Capture only the test window's rectangle (`CopyFromScreen` of that rect), never the whole screen. A see-through window still shows what is behind its clear margin, so delete the captures once they have been looked at.

## Before asking for the go

Say what will happen and for how long, ask for hands off, and run the harness's own dry checks first (the helper starts and answers, the script parses). A run that stalls in front of someone waiting costs more than the minute those checks take.

## Related

- [[intercept-tauri-ipc-in-a-cdp-test]]: stopping a test's click from launching something real.
- [[tauri-hidden-window-reveal-needs-show-and-a-grant]]: what the window under test has to do to be shown with the keyboard, and what that cost here.
- [[a-shared-dev-app-is-shared-state-between-ai-sessions]]: who else is driving the same running app.
