---
stack: [tauri, webview2, chrome-devtools-protocol, testing]
kind: gotcha
last_verified: 2026-12-20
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

## Faking the trigger by setting the app's own store (2026-12-20)

A third need: testing a surface that only exists while something real is happening (a game running), when the real trigger must not fire. Here a "Playing now" chip had to be measured, and the real path, a game starting, also opens a recap window over the screen, starts a capture loop and tells the Rust side. Emitting the app's own event (above) would have run all of that.

If the surface reads a **module store**, set the store. In a Vite dev app the page can import the very module the app uses and call its setter:

```js
// over CDP, Runtime.evaluate with awaitPromise
import('/src/features/process-watch/activeGameState.ts')
  .then((m) => m.setActiveGame({ appid: 489830, startedAt: Date.now() - 83 * 60000 }));
```

Every surface that reads the store reacts as in real use (the chip, Home's "Playing now", every Play button), and none of the trigger's side effects run. Twenty-one checks passed with no game launched, a window never opened, and the same trick let a check walk the clock over an hour's turn by setting a start time 59 minutes 57 seconds back.

Three rules:

- **Same URL, same instance, until the file is hot-edited.** After an edit the app's importers carry a `?t=` stamp and a bare-path import is a second copy that the app never sees ([tauri-multiwindow-dev-hmr-stranding.md](./tauri-multiwindow-dev-hmr-stranding.md) has the mechanism and how to read the real specifier from the served importer). Writing through the wrong copy fails silently, so check the surface reacted, or reload once first.
- **Always clear it in a `finally`.** A probe that dies midway leaves the app believing the thing is still happening until a reload.
- **It only reaches what reads the store.** A component fed by props from a hook's private state cannot be driven this way. That is a design reason, beyond the usual ones, for a surface to read the shared store itself: the chip was rewritten to do so before it was built, and that is what made it testable at all.

What it does not prove is the trigger itself and what follows it (the window that opens when the real thing ends). That still needs one real run, or the app's own fake-trigger tool, with the owner's yes if it takes the screen.

## Or skip the IPC altogether: set the component's state (2026-12-21)

*Found on Playmoir (desktop): a Play button that opens `steam://` and then waits up to 15s for the game. The probe had to see the waiting state and its give-up without launching anything.*

When the press itself is the danger, do not press, and do not stub. `Object.getOwnPropertyDescriptor(window.__TAURI_INTERNALS__, name)` reports `invoke`, `ipc` and `postMessage` all non-writable and non-configurable, and a `fetch` wrapper that answers wrongly makes Tauri fall back to the other channel, which fires the real call. Set the state the press would have set, through React's own bookkeeping:

```js
const k = Object.keys(el).find((x) => x.startsWith('__reactFiber$'));   // el: the button's DOM node
let f = el[k];
while (f && !(f.type && f.type.name === 'PlayButton')) f = f.return;     // up to the component, by name
let h = f.memoizedState;                                                 // its hooks, in order
while (h && !(typeof h.memoizedState === 'boolean' && h.queue?.dispatch)) h = h.next;
h.queue.dispatch(true);
```

- **Pick the hook by the type and value of its state** (a boolean; a string from a known set), not by its position: a hook added later moves it.
- The component's own effects then run for real. Here its 15-second timer fired and the give-up was measured frame by frame.
- It also reaches a state that sits behind credentials: a sign-in page's "offer" and "waiting" views were shown on a signed-in machine by dispatching `'idle'` and `'waiting'`, read, and put back in a `finally`.
- **Dev builds only**: component names and the fiber key survive there.
- **Say what was not exercised.** The press handler never ran, so a guard inside it ("a second press does nothing") is read in the code, not tested. Write that sentence in the report.
