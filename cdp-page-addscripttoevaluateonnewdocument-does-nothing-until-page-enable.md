---
stack: [cdp, webview2, testing, tauri]
kind: gotcha
last_verified: 2026-12-19
---

# Over CDP, `Page.addScriptToEvaluateOnNewDocument` is accepted and never runs until `Page.enable` has been sent

**One-liner:** the call returns an identifier whether or not the Page domain is enabled, so a script meant to run from a page's first moment silently does nothing; send `Page.enable` first, and the script runs on the next load.

*Playmoir desktop (Tauri 2, WebView2's debug port), 2026-12-19: a per-frame sampler meant to watch the app's 400 ms start splash logged nothing at all. No error, no rejected call, and `window.__bootLog` simply did not exist after the reload. Enabling the Page domain first was the whole fix; confirmed by a one-line script that set a counter (0 runs without `Page.enable`, 1 with).*

## The shape

```js
await send('Page.enable');   // without this the next call is accepted and inert
const { result } = await send('Page.addScriptToEvaluateOnNewDocument', { source: SAMPLER });
await send('Page.reload');
await sleep(7000);
const log = await evaluate('JSON.stringify(window.__bootLog ?? [])');   // same socket, after the reload
await send('Page.removeScriptToEvaluateOnNewDocument', { identifier: result.identifier });
```

Three things that are easy to get wrong:

- **`Runtime.enable` is not enough.** A harness that only evaluates expressions never needs the Page domain, so it is usually not enabled. The script registration lives in that domain.
- **The socket survives `Page.reload`.** There is no need to reconnect to read what the script collected; a reconnect only loses any console listener set up before it.
- **Remove the script when done.** It stays registered on that target for the life of the session and runs on every later load, including the reloads of whoever uses the app next.

## What it is for

A thing that lives for less than a second after a load cannot be caught by connecting and looking: by the time `Runtime.evaluate` runs, it is gone. A sampler installed for the new document can record, every animation frame from the first script on, whether the element exists, its `data-` state, its computed opacity, and what is mounted under it. That is how a splash is proven to be the first paint (opacity 1 on its first frame, no fade in), to hold the app back until it is up, and to leave exactly once.

The same trick answers "what did the page look like before my code ran" for any start-up defect: a flash of the wrong theme, a layout that jumps once fonts load, a window that paints before its data.

## Related

- [verify-motion-frame-by-frame.md](./verify-motion-frame-by-frame.md): sampling an animation once it can be reached.
- [intercept-tauri-ipc-in-a-cdp-test.md](./intercept-tauri-ipc-in-a-cdp-test.md) and [film-a-desktop-app-over-cdp-fake-mic-and-second-window.md](./film-a-desktop-app-over-cdp-fake-mic-and-second-window.md): other things done over the same port.
- [negative-control-before-trusting-a-probe.md](./negative-control-before-trusting-a-probe.md): an empty log is a result only once the sampler is known to run.
