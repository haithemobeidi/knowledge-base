---
stack: [tauri, webview2, desktop, testing]
kind: pattern
last_verified: 2026-12-15
---

# Tauri 2: a file dropped on the window arrives with its path, and with permission to read it

**One-liner:** The web view's own `drop` event never carries a file's path; `getCurrentWebview().onDragDropEvent` does, and at the drop Tauri also adds that file to the asset scope, so `convertFileSrc(path)` can show it at once with no new command and no wider scope. The same is true of a file picked through `plugin-dialog`'s `open()`.

*Playmoir desktop, 2026-12-14: dropping a cover image on the Add game dialog and showing it before it is saved. Read in the installed sources, not a blog: tauri 2.10.3 `src/manager/webview.rs` (the `DragDropEvent::Drop` arm calls `scopes.allow_file(path)` for each path) and `@tauri-apps/plugin-dialog` 2.7 (`open()`'s doc: "The selected paths are added to the filesystem and asset protocol scopes ... not persisted").*

## What you get

```ts
import { getCurrentWebview } from '@tauri-apps/api/webview';

const unlisten = await getCurrentWebview().onDragDropEvent(({ payload }) => {
  if (payload.type === 'enter' || payload.type === 'over') setOver(true);
  else {
    setOver(false);
    if (payload.type === 'drop') onDrop(payload.paths);
  }
});
```

- `enter` and `drop` carry `paths`; `over` fires continuously with a position only; `leave` has no payload.
- With the default `dragDropEnabled: true`, HTML5 drag events for files do not reach the page on Windows at all: this event is the only way in.
- `core:default` already allows listening; nothing to add to the capabilities.
- The scope grant lasts until the app restarts. Copy the file into your own folder on save; never store the dropped path as the record.
- `onDragDropEvent` returns a promise: in a React effect, guard the cleanup against the listener arriving after the unmount (`if (gone) unlisten(); else stop = unlisten`).

## Do not hit-test the position unless you must

`payload.position` is in **physical** pixels (divide by the scale factor), and the docs warn it is wrong while DevTools is docked. If only one thing on screen can take a file (a dialog is open, its cover slot is the target), make the whole window the target and light the slot while a file is held over the window. It is also the friendlier behaviour: a near miss still lands.

Check the file type yourself (the extension against the same list the Rust side accepts): a drop is not filtered the way a picker is.

## Testing it without a real drag

A real OS drag cannot be driven over CDP (`Input.dispatchDragEvent` goes to the page, not to the host's drop target). Send Tauri's own event from the page instead:

```js
const label = window.__TAURI_INTERNALS__.metadata.currentWebview.label;
await window.__TAURI_INTERNALS__.invoke('plugin:event|emit_to', {
  target: { kind: 'Webview', label },
  event: 'tauri://drag-drop',            // also tauri://drag-enter, tauri://drag-leave
  payload: { paths: ['C:/…/a.png'], position: { x: 300, y: 300 } },
});
```

This exercises your handler but **skips the scope grant**, which happens in Rust on a real drop. Put the test file inside a folder the asset scope already allows, or the preview 403s and you chase a bug that is not there. One real drag by a human still has to happen once: the scripted event proves the handler, not the operating system's half.

Related: `intercept-tauri-ipc-in-a-cdp-test.md` (stopping a test's click from running a real command).
