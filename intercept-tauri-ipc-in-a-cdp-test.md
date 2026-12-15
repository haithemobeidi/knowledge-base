---
stack: [tauri, webview2, chrome-devtools-protocol, testing]
kind: gotcha
last_verified: 2026-12-13
---

# Stopping a CDP test's click from launching anything in a Tauri app: wrap `fetch`, not `__TAURI_INTERNALS__.invoke`

**One-liner:** `window.__TAURI_INTERNALS__.invoke` is non-writable, so assigning a stub to it fails silently and the real command still runs (a tester launched a real game through Steam that way). Tauri 2's IPC goes over `fetch` to `ipc.localhost`, so wrap `window.fetch` and answer or drop requests to that host instead, and prove the catch with a harmless canary command before any real click.

*Playmoir desktop, 2026-12-03, testing a Play button over the WebView2 debugging port.*

## Why the obvious stub fails

The internals object is defined with non-writable properties. `window.__TAURI_INTERNALS__.invoke = spy` throws nothing outside strict mode and changes nothing, so the test believes it is safe while every click reaches Rust.

## The pattern

1. Before clicking, wrap `fetch` in the page: for URLs on `ipc.localhost` whose path names the command you must not run (a launch, a delete, a purchase), record the call and resolve a fake `Response`; pass everything else through.
2. Fire a harmless command through the app's own code path and confirm the wrapper recorded it. Only then click the real button.
3. Report what the wrapper caught, so "the click fired the command" is proven without the command running.

On Windows the IPC can fall back to `postMessage` ("IPC custom protocol failed, Tauri will now use the postMessage interface"), which bypasses a `fetch` wrapper: the canary is what catches that case.

## Related

- [film-a-desktop-app-over-cdp-fake-mic-and-second-window.md](./film-a-desktop-app-over-cdp-fake-mic-and-second-window.md): driving the same app over CDP for video.
- [a-shared-dev-app-is-shared-state-between-ai-sessions.md](./a-shared-dev-app-is-shared-state-between-ai-sessions.md)

## The same wrap counts calls, and this article was not read before the next brief (2026-12-13)

Ten days after this was written, a tester brief on the same app prescribed `__TAURI_INTERNALS__.invoke = …` again, this time to COUNT one command's calls (was an AI summary requested once or twice?). The assignment was ignored as described above, the counter stayed empty, and the first of three measurements was lost before the tester switched to wrapping `fetch` by itself. Two additions:

- **Counting is the same wrap, read-only:** record `new URL(input).pathname` and the parsed body for `ipc.localhost/<command>`, then call the real `fetch`. The body carries the command's arguments, which is how the run also saw which fields the call asked the backend to keep.
- **Install it once.** A second wrapper stacked on the first records every call twice; guard with a flag on `window` and assert the counter is empty before the step being measured.

The process half: before writing a test brief that names a technique, ask the Knowledge Base whether the technique is already a known trap. This one was, in this project's own words.

## Sending Tauri's own events from a test (2026-12-14)

The reverse need: making the app believe the host did something a test cannot do, such as an OS file drag. `invoke('plugin:event|emit_to', { target: { kind: 'Webview', label }, event: 'tauri://drag-drop', payload: { paths, position } })` from the page reaches the app's `onDragDropEvent` handler (the label is `window.__TAURI_INTERNALS__.metadata.currentWebview.label`). It runs your handler and skips whatever Rust does on the real event; for a drop that is the asset-scope grant, so the file must already sit in an allowed folder. Details in `tauri-a-dropped-file-brings-its-path-and-its-read-grant.md`.
