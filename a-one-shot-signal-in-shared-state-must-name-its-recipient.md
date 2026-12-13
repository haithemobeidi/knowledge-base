---
stack: [web, react, state, navigation, testing, debugging]
kind: gotcha
last_verified: 2026-12-13
---

# A one-shot signal held in shared state must name who it is for, and is tested from every screen it can arrive on

**One-liner:** "Open the form now" kept as a bare flag in app-level state is answered by whichever component is mounted when it is set. If the signal is set a beat before the screen switches to its real target, the screen that happens to be open answers it first, marks it handled, and the right screen then mounts and skips it. Put the recipient's id in the signal and have every listener check it; and test the signal from every starting screen, because the bug only exists on the ones nobody thought to start from.

## Where it was found, and how it was verified

Playmoir (Tauri 2 + React 19), 2026-12-13. When a watched game closes, the app opens that game's page with the "log your session" composer already open. The nav hook held the ask as `{ playedMs }`: it set the ask, then switched to the game's page through a View Transition, whose update runs on the next frame. Each game page had an effect that answered a new ask once, remembering answered asks in a module-level `WeakSet` so that a page opened again later would not start writing uninvited.

The founder reported twice that after really quitting a game the window came forward on the right page with no composer. Faked game endings always worked. Three recorded real launches worked too: from the game's own page, from Home, and from the tray. The app's own event log showed the watcher had fired every time, so the fault was after it.

The one starting place nobody had tried was another game's page. With that page open, the ask reached it first (same prop, different game), its effect added the ask to the answered set, and a frame later the target page mounted and found the ask already answered. It reproduced on demand once named, and the founder's two failures fit: each time they had just been looking at a different game's page.

After the fix (`{ gameId, playedMs }`, and the page's effect returns unless `write.gameId === gameId`), the same case opens the composer, the other starting screens still do, and a page opened by hand afterwards does not. The founder confirmed it on a real quit.

## The mechanism

Three things combine, and each is reasonable alone:

1. The signal lives above the screens (app-level state, a store, a context), so every screen that can show the feature receives it.
2. It is set before navigation finishes. Any async hop does it: a View Transition's update callback, a route change, a `flushSync` scheduled for the next frame.
3. It is consumed once, with a "handled" mark kept outside the component (a `WeakSet`, a ref on the store, clearing the flag) so that a remount does not replay it.

With all three, the wrong instance consumes the signal and the mark outlives it. Nothing errors and nothing is logged.

## The fix

- **Address the signal.** Carry the id of the thing it is for (`gameId`, `entryId`, a route key) and have the consumer check it before marking it handled. A signal that cannot say who it is for is a broadcast.
- Or set the signal in the same update that mounts its target, so no other instance ever renders with it. Addressing is sturdier: it survives a later change in ordering.
- Keep the "handled" mark keyed to the signal object, not to a boolean, so that a new ask is always a new signal.

## Testing it

A cross-screen signal has one test per screen it can arrive on, not one per destination. List the screens that mount a consumer (here: every game's page), and start the trigger from each kind: the target itself, the app's home, a sibling of the target, and the window hidden. "It works from Home and from the page itself" leaves the sibling case untested, and that was the only one broken.

When a user reports a failure that every scripted run passes, ask what was on screen before, not only what they did.

## Finding it: read the running app's own log without reloading it

Two techniques found this without changing any code:

- **Read in-memory state from a dev page by importing the module.** In a Vite dev app, `await import('/src/features/debug/debugStore.ts')` from the page (over the DevTools protocol) returns the same module instance the app is using, so an in-memory event log can be read after the fact. A reload would have destroyed the evidence of the failed run. If the import URL carries a query in your setup, take the exact URL from `performance.getEntriesByType('resource')`.
- **Attach a recorder, then run the real thing.** A script evaluated in the page kept a timeline: a `MutationObserver` logging when the page node and the composer host appeared or disappeared (tagging each node with an id, so a remount shows as a new number), wrappers on `document.startViewTransition` and `history.pushState`, key, focus, visibility and resize events, console errors, and whether frames were being drawn. Three real runs that passed ruled out the window's state, the transition and a remount in minutes, which is what pointed at the starting screen.
