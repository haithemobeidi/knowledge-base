---
stack: [chromium, edge, cdp, node, prototyping, testing, windows]
kind: technique
last_verified: 2026-12-03
---

# Screenshot and click through an HTML mock with no Playwright: drive headless Edge over the DevTools protocol from Node 24 alone

**One-liner:** Node 24 has `fetch` and `WebSocket` built in, so about 60 lines drive a headless browser with no packages: launch `msedge --headless=new --remote-debugging-port=N --user-data-dir=<temp>`, read the page's `webSocketDebuggerUrl` from `http://127.0.0.1:N/json`, then send `Page.navigate`, `Runtime.evaluate` (run a setup script: click toggles, set a window size, return measurements) and `Page.captureScreenshot` with a `clip` of one element. Delete the temp profile when done: one session's runs left 99 profile folders behind, and a fresh Edge profile on Windows can sign into the user's account and sync their tabs ([headless-edge-scratch-profile-syncs-your-account.md](./headless-edge-scratch-profile-syncs-your-account.md)).

*Playmoir's redesign mock, 2026-12-02 and 12-03: hundreds of renders comparing layouts at 600 to 1392 tall, and a phone-size check with mobile emulation.*

## The shape

```js
const proc = spawn(edge, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, '--window-size=3900,1700', 'about:blank']);
const page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === 'page');
const ws = new WebSocket(page.webSocketDebuggerUrl);   // send({id, method, params}), match replies by id
await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
await send('Page.navigate', { url });
const v = await send('Runtime.evaluate', { expression: `(async () => { ${setup} })()`, awaitPromise: true, returnByValue: true });
const shot = await send('Page.captureScreenshot', { format: 'png', clip: { x, y, width: w, height: h, scale: 1 } });
```

## What made it useful

- **Return measurements, not just pictures.** The setup script returned numbers (a headline's line count, the gap between the hero and the shelf, whether a dock fitted), which caught layout regressions a screenshot would hide.
- **Catch errors.** Push `window.addEventListener('error', …)` messages into an array in the setup and return it with the measurements.
- **Wait for real timers.** Headless timers and animation events can run late; wait generously before measuring, and clean up with a timer as well as `finish` in the page itself ([animation-cleanup-needs-a-timer-not-only-the-finish-event.md](./animation-cleanup-needs-a-timer-not-only-the-finish-event.md)).
- **A phone:** `mobile: true`, the phone's width and height, `deviceScaleFactor` 2 to 3; read the layout width from `document.documentElement.clientWidth`.
- **Kill the browser and delete the profile in a `finally`**, so a run that throws doesn't leave either behind.
- **A reused profile serves cached CSS and JS** (Playmoir, 2026-12-05): a mock change "had no effect" and the numbers came back identical run after run because the `--user-data-dir` was kept between runs. A fresh profile per run, or `Network.setCacheDisabled({ cacheDisabled: true })` before navigating, showed the change at once. Suspect the cache before the edit.
