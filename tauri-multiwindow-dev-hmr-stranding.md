---
stack: [tauri, vite, multiwindow]
kind: gotcha
last_verified: 2026-12-16
---

# Multi-window Tauri + Vite dev: an entry-file edit can strand an always-on-top window

**One-liner:** in dev, every open Tauri window is a connected Vite client. An edit to a module that can't Fast Refresh (the entry file always qualifies — it has no component exports) triggers a **full page reload in every connected webview at once**. A reload forced into a secondary window mid-life can wedge that webview's IPC — and if every way to dismiss that window lives in its own JS, you now have a frameless, transparent, always-on-top window stranded over the desktop that nothing in the app can remove.

## Symptom

While an agent/dev is saving files, a secondary window (in-game overlay, recap splash, tray popover) suddenly:

- re-renders blank or with empty data (its post-reload fetches failed),
- ignores every dismiss affordance — button, click-away, auto-dismiss timer, hotkey handled in JS,
- may show a **ghost of its pre-reload frame** behind the live render (transparent windows don't clear the old compositor frame),
- survives closing the main window (close-to-tray keeps the process alive; the stranded window belongs to that process).

Task Manager appears to be the only way out. The terminal shows the tell:

```
[vite] (client) hmr invalidate /src/main.tsx Could not Fast Refresh ("true" export is incompatible)
```

— repeated once per connected webview. That message is vite-plugin-react's (badly worded) way of saying the module has no refreshable component exports; the invalidation reaches the entry, so Vite falls back to `full-reload`, pushed to **all** clients.

## Cause chain

1. Entry files (`main.tsx` with `createRoot`, window-mode branching) can never Fast Refresh → any edit to them = full reload everywhere. Component-file edits are safe (they self-accept).
2. The reload lands in a webview that was mid-lifecycle; its IPC bridge can come back wedged (data queries fail, `invoke` rejects).
3. Every dismiss path funnels through webview-side IPC — typically one shape: `getCurrentWindow().destroy().catch(() => {})`. With IPC dead, `destroy()` rejects and the `.catch` **swallows it silently**. All escape routes were the same broken route.

## Fix (two layers)

**Design layer — the dead-man must live in Rust, never in the window's own JS.** Register a global shortcut whose handler destroys the overlay-family windows directly:

```rust
// In the global-shortcut handler — pure Rust, works when the webview is brain-dead:
pub fn destroy_overlay_windows(app: &AppHandle) -> bool {
    let mut destroyed = false;
    for label in ["overlay", "recap"] {
        if let Some(win) = app.get_webview_window(label) {
            let _ = win.destroy();   // never consults the webview
            destroyed = true;
        }
    }
    destroyed
}
```

Reuse an existing muscle-memory hotkey if you have one (e.g. the same combo that opens the overlay: "clear any stuck overlay first, else open"). The property that matters: `WebviewWindow::destroy()` is a window-manager operation — it succeeds regardless of the webview's health.

**Workflow layer — close secondary windows before saving files in dev**, especially before edits to the entry or any non-Fast-Refreshable module. If an AI agent is doing the editing, make this an explicit session rule; the agent's save bursts are exactly the trigger.

## A second way in: a lazily imported screen that also exports a helper

**Found 2026-12-02 (Playmoir desktop 2.0 port).** The redesign's shell, `RedesignApp.tsx`, was loaded by `main.tsx` through `import('./redesign/shell/RedesignApp')`, and it exported a plain function (`prepareDocument`) beside the component. A module that exports anything but components is not a Fast Refresh boundary, so every edit to it invalidated up the import chain to the entry; the entry re-ran and called `createRoot` again on the same container. The console said: "You are calling ReactDOMClient.createRoot() on a container that has already been passed to createRoot() before". Nothing looked broken, which is why it hides: the second root quietly takes over.

**Fix:** a component module exports only components. Setup that must run before first render runs at module scope instead (it executes when the chunk loads, before the importer's `.then` mounts), and helpers live in their own files. **Verified** by touching the file with a console listener attached: Vite logged `hot updated: /src/redesign/shell/RedesignApp.tsx` and no error.

## Scoping — is this a production bug?

The *trigger* is dev-only: shipped builds have no Vite and no live-reload. But the *design flaw* it exposes — all dismiss paths behind a single fragile IPC call with a swallowed error — is production-real; anything else that kills the webview's JS (crash loops, OOM, a wedged render) strands the window identically. Ship the Rust dead-man regardless. (A crashed-webview fallback UI does not cover this: the webview here is alive enough to render, just unable to execute its dismiss.)

## What NOT to do

- Don't add retry loops around `destroy()` in JS — if IPC is dead, retries are dead too.
- Don't make the escape "close the main window" — close-to-tray apps keep the process (and the stranded window) alive.
- Don't auto-destroy overlay windows on every reload/game-exit as the fix — a healthy overlay may be holding unsaved user input (a half-typed note); destroying it costs data. The dead-man is user-invoked for exactly this reason.

## HMR leaves startup-registered subscriptions on the old copy of a module

Found 2026-12-12: after a hot reload changed a shared guard registry (a module-level `Map`), the sync mirror, registered once at app start, kept calling the OLD copy of that module, while the status buttons marked the NEW copy. The mirror saw no guard at all, and a tester's run measured "the fix does not hold" when the fix had never been loaded on that path. Vite re-executes the importers it can reach from an HMR boundary, but a subscription created at startup (a PowerSync `watch`, a Tauri event listener) still holds functions from the old module graph. Rule: after changing any module that long-lived listeners import (sync, guards, stores), do a full page reload before testing; say so in every tester brief.

## Hot-swapping a store or a DB-handle module looks like data loss

Found 2026-11-23 (LLM Hub, Tauri 2 + Zustand + `@tauri-apps/plugin-sql`). An edit to the chat feature's `store.ts` hot-swapped it: the new module copy started with an empty store and a null DB handle, because the startup code that loads chats and opens the database runs once, from the entry. The window showed no chats and every save failed; the database held all of them. Same root as the section above: app-lifetime state lives in a module instance, and HMR replaces the instance without re-running startup.

**Fix:** force a full reload for those modules instead of a hot update, from a small Vite plugin: `handleHotUpdate({ file, server })` → when `file` ends with a feature's `store.ts` or `db.ts`, `server.ws.send({ type: 'full-reload' })` and return `[]`. Verified: a store edit reloads with every chat intact; a component edit still hot-swaps.

## Any watched file change can full-reload the window, docs included

Found the same day: editing a markdown file mid-test full-reloaded the dev window and dropped an in-flight streamed reply. Every change Vite's watcher sees reaches the plugins, even for a file the app never imports, and this one ended in a full reload (which plugin decided that was not isolated). **Dead end:** Tailwind's `@source not "…"` stops it scanning those files for class names, not the reload. **What works:** `server.watch.ignored` in `vite.config.ts` for docs, notes and scripts, so the watcher never reports them. Verified against a no-edit baseline. This matters most when an AI agent edits docs while a tester drives the running app.

## A devtools `import()` of a hot-updated module is a second instance

Found 2026-11-23: probing app state from the console with `await import('/src/features/chat/store.ts')` reported "0 chats" while the app showed all of them. After a hot update the page holds the module at a versioned URL (`store.ts?t=…`); a plain `import()` of the bare path loads a **fresh** instance with its initial state. To inspect live state, read the DOM, or import the exact versioned URL the page itself loaded.

**It outlives a full page reload, and writing through it is worse than reading (2026-12-13, Playmoir desktop).** After files were edited and the window fully reloaded "by the rule", the app still imported the edited module as `registry.ts?t=<stamp>`: the stamp lives in the dev server's module graph for as long as the server runs, not in the page. A test script that did `import('/src/.../registry.ts')` and raised a guard there raised it in a second copy the app never reads, so the app behaved as if nothing was guarded and the check produced a clean-looking, meaningless result (here: "the change landed 2 ms after release", because it had never been held). What works: fetch the served source of a module that imports it and take the URL from there, then import that:

```js
const src = await (await fetch('/src/features/sync/cascadeMirror.ts')).text();
const url = src.match(/["'](\/src\/features\/library\/registry\.ts[^"']*)["']/)[1];
const registry = await import(url);   // the app's own instance
```

Observed, same run: calling the app's *functions* through a bare-path import still worked, because Vite rewrites the imports inside that module to the stamped URLs, so the second copy of the function module shares the app's copy of everything it imports. Only state held by the module you imported directly is doubled. Build a "did my test's write reach the app" assertion into any check that sets module-level state (here: the row must stay unchanged while the guard is held).

**It can look like a production outage (2026-12-15).** A tester read "sync will not connect after a reload" on a new build: its bare `import()` of the database module had opened a second PowerSync client that never connected, while the app's own was connected throughout. Two DB workers in the CDP target list is the sign. The stamped URL stays after a full reload, until the dev server restarts. `performance.getEntriesByType('resource')` finds it only among the first 250 files a page loads. From CDP that limit can be lifted before the reload (`Page.addScriptToEvaluateOnNewDocument` with `performance.setResourceTimingBufferSize(5000)`), and the last matching entry is then the app's own URL; check a live flag on what you imported (`db.connected === true`) before trusting it, since calling `connect()` on the second client hangs (2026-12-16). Without CDP, follow the app's own imports instead: fetch `/`, take the `/src/main.tsx…` URL, and walk every `"/src/….ts(x)?t=…"` in the served sources, keeping one URL per path.
