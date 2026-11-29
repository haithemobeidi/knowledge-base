---
stack: [steamos, decky, steam, cef, react, typescript]
kind: gotcha
last_verified: 2026-11-29
---

# A Decky Loader plugin's frontend runs in one window and draws in others, survives its own reloads, and gets numbers from Steam that are not what the docs say

**One-liner:** a Decky plugin's code runs in Steam's `SharedJSContext`, but its routed pages draw in the "Steam Big Picture Mode" window and its panel in the Quick Access window, so styles in the code's own document never reach them. After an update or reload two copies of the code run at once, so state in module scope breaks across screens. Steam reports a non-Steam shortcut with its own appid (2,147,483,648 or more), not 0. And Steam's UI draws vector shapes with four levels of edge coverage, so small SVG icons look stair-stepped. Each has a fix below.

*Playmoir's Decky plugin, 2026-11-03 to 11-29: Steam stable with Decky Loader 3.3.1, on a real Steam Deck (SteamOS) and an AYN Odin 3 (ArmadaOS). Each trap was seen on a device and each fix verified there; the edge coverage was measured from the real screen.*

## 1. The code runs in one document; the UI draws in others

Steam's debug port (8080) lists separate targets: `SharedJSContext` (where every plugin's JavaScript runs), "Steam Big Picture Mode" (where routed pages render) and `QuickAccess_uid2` (the Quick Access panel). React portals the plugin's tree into those windows, but a `<style>` appended to the code's own `document.head` stays in `SharedJSContext`. Symptom: the routed page was white and unstyled, Steam's footer showed mid-page, labels ran into their counters.

**Fix:** render the `<style>` element inside each surface's own root component, so it lands in whichever document that surface draws in. Anything else that asks for "the window" (the pixel ratio, a `ResizeObserver`, `createElement`) should come from the element's own `ownerDocument.defaultView`, not the global.

## 2. Two copies of the code run after an update or reload

An update, or Decky's "Reload", loads a fresh copy of the plugin's frontend module. Screens already open keep running the **old** copy: a patch on Steam's game page, and the Quick Access panel if it was open. A route opened afterwards draws from the **new** copy. State kept in module scope is per copy, so the old copy wrote it and the new copy read null. Symptom: pressing the plugin's line on a game page left open across the update opened the plugin's recap screen reading "No game selected". Reproduced on demand by reloading the plugin with a game page open, then pressing the line.

**Fix:** keep state that crosses screens on `window`, the one object every copy shares, under one namespaced key, and **validate it on read** (Zod or similar), since an older or newer copy may have written a different shape:

```ts
const KEY = '__myPluginRouteSubject';
function subject(): Record<string, unknown> {
  const w = window as unknown as { [KEY]?: Record<string, unknown> };
  return (w[KEY] ??= {});
}
export function getTarget(): Target | null {
  const parsed = TargetShape.safeParse(subject().target);
  return parsed.success ? parsed.data : null;
}
```

A copy that predates the fix still writes to module scope, so the first update that ships the fix can still show the bug once; reopening the screen works.

## 3. A non-Steam shortcut has its own appid, not 0

`SteamClient.GameSessions.RegisterForAppLifetimeNotifications` reports a non-Steam shortcut with its **shortcut appid**, not `unAppID: 0` as older plugin code assumes. From the Deck's own log: `started: Pokemon Scarlet (appid 3340316773)`, `started: EmulationStationDE (appid 3888454589)`. A shortcut's id always has the top bit set (the `crc32 | 0x80000000` that Steam ROM Manager computes), so it is 2,147,483,648 or more, far above any store appid.

Code that treats 0 as "not a Steam game" therefore files the shortcut as a Steam game under an id no store page has, and the id **overflows a signed 32-bit column** (Postgres `integer` tops out at 2,147,483,647, so a JSON schema that only checks "is an integer" lets it through to the database, which rejects it).

**Rule:** `appid >= 2 ** 31` is a shortcut; treat it as "no appid" everywhere the plugin takes an appid from Steam, and identify the game by name instead. The id is per device (Steam derives it from the program's path and name), so it cannot match the same game on another machine either.

## 4. Small vector icons come out stair-stepped

Steam's UI (Chromium/CEF) draws vector shapes with **four levels of edge coverage**: every edge pixel is 25, 50 or 75 % covered, never anything between. Text is spared, so a small SVG icon looks jagged beside its own label. It held for inline SVG, an SVG `<img>`, and an element promoted to its own layer (`will-change`). Measured with `gamescopectl screenshot /tmp/x.png`, which captures what gamescope actually shows; a CDP `Page.captureScreenshot` did **not** show it, so judge from the real screen.

**Fix:** draw the icon in software and hand Steam finished pixels:

- A 2D canvas created with `getContext('2d', { willReadFrequently: true })` is CPU-backed in Chromium and computes exact coverage.
- Draw at the box's exact device-pixel size: `ResizeObserver` with `{ box: 'device-pixel-content-box' }`, reading `devicePixelContentBoxSize`. Not `getBoundingClientRect`: it includes transforms, and Steam scales a page while it animates in, so a size measured then comes out too small.
- Show it as a `background-image` sized in CSS pixels (device size / `devicePixelRatio`), or as a `mask-image` over `background-color: currentColor` where the system tints the icon (Decky's plugin list and Quick Access tab do).
- Set `image-rendering: pixelated`. The box rarely starts on a whole device pixel (0.4 px off on the Odin's game page), and a smoothly sampled bitmap is blended across the gap, which softens every edge; sampled pixel for pixel it lands as drawn.

## 5. Smaller traps

- **Focus styling:** Steam paints a focused `DialogButton` white with dark text, so the plugin's own light text vanishes. Restyle focus, and Steam's grey row highlight, through Decky's `gamepadDialogClasses.Field` / `.HighlightOnFocus` (resolved at runtime, so they survive Steam updates), plus `:has()` (Chromium 126 has it).
- **Game art:** `appStore.GetCachedVerticalImageURLForApp` no longer exists on stable Steam, and the `Custom*` art getters return only art the user set. The real files are at `/assets/<appid>/library_hero.jpg` and `/assets/<appid>/logo.png`, or `/assets/<appid>/<hash>/…` in the hashed librarycache layout. That local path 404s for a game Steam never cached; fall back to Steam's CDN, which allows any origin.
- **Webfonts** load from Google Fonts inside Steam's windows.
- **Quick Access** cannot be read or captured over the debug port while it is closed.

## Driving Steam over its debug port

The debug port serves screenshots and evaluation without touching the device. Over SSH: `ssh -N -L 18080:127.0.0.1:8080 <user>@<host>`, then a Node 24 script (save it as `.mjs` so top-level await works):

```js
const [port, expression] = process.argv.slice(2);
const t = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((x) => x.title === 'SharedJSContext');
const ws = new WebSocket(t.webSocketDebuggerUrl.replace(/\/\/[^/]+\//, `//127.0.0.1:${port}/`));
ws.onopen = () => ws.send(JSON.stringify({ id: 1, method: 'Runtime.evaluate', params: { expression, awaitPromise: true, returnByValue: true } }));
ws.onmessage = (m) => { console.log(m.data); ws.close(); };
```

Useful expressions:

- `DeckyBackend.call('loader/reload_plugin', '<Plugin>')`: reload a plugin.
- `DeckyBackend.call('loader/call_plugin_method', '<Plugin>', '<method>', arg1, arg2)`: call its Python backend. The arguments are spread, not an array.
- `SteamUIStore.WindowStore.GamepadUIMainWindowInstance.Navigate('/library/app/<appid>')`: open a page.
- `SteamClient.Apps.RunGame(…)` / `TerminateApp(…)`: start and stop a game. Never on someone else's device unasked.

Git Bash rewrites arguments that start with `/library/…` into Windows paths; set `MSYS_NO_PATHCONV=1` before passing a route to a script.

## Related

- [decky-plugin-sideload-and-self-update.md](./decky-plugin-sideload-and-self-update.md): shipping the plugin outside the store, and the update path.
- [decky-python-trusts-no-certificates-on-fedora.md](./decky-python-trusts-no-certificates-on-fedora.md): the backend's own trap on Fedora-based images.
- [partial-coverage-edges-half-over-half.md](./partial-coverage-edges-half-over-half.md): another way edge pixels betray you.
- [resize-observer-reset-then-measure-early-return.md](./resize-observer-reset-then-measure-early-return.md): ResizeObserver's own trap.
