---
stack: [react, dom, ui]
kind: gotcha
last_verified: 2026-12-14
---

# An element removed from under a still pointer never fires mouseleave: derive "still pointed" from the data

**One-liner:** hover state built from `mouseenter` / `mouseleave` goes stale when the hovered element is removed while the cursor stays put (a card the user dismissed with its own button, a list item deleted by a sync): no `mouseleave` fires, and nothing new fires `mouseenter` until the pointer moves. Treat the pointed item as valid only while it is still in the rendered list (`pointed && items.some(i => key(i) === key(pointed))`), and fall back to the resting state otherwise.

*Playmoir desktop 2.0, Home, 2026-12-07: after "Let it go" removed a postcard, the hero above kept showing the game that had left the shelf. Fixed in one line; tester-proven.*

## The reverse: an element uncovered under a still pointer DOES get mouseover (2026-12-08)
Closing an overlay uncovers whatever lies under a pointer that has not moved, and the browser fires `mouseover` / `mouseenter` on it. A hover-intent UI reads that as the user pointing: Playmoir's Home swapped its hero to the uncovered card and the card's buttons jumped 45 px, right after a sheet closed. Guard: after a close, ignore hover until a `pointermove` with real movement (a few pixels). Found with per-frame instrumentation; by eye it looked like a random flicker.

## A click that acts on the last hover does nothing for a tap (2026-12-10)
A handler that acts on whatever the last hover pointed at (`pointermove` sets `at`, the click reads `at`) does nothing for a tap, or for a click that arrives with no move before it. Derive the target from the click's own coordinates. Tests miss this: `el.dispatchEvent(click)` after a synthetic move never sees it, and never sees anything covering the element either. Test with real input (CDP `Input.dispatchMouseEvent`) and check `document.elementFromPoint` at the spot first. (Playmoir desktop 2.0, the game page's arc.)

## A page scrolling under a still pointer re-hovers everything that passes (2026-12-14)
A grid of 412 covers with a hover-intent rule ("rest on a cover for 300 ms and the window's art turns to that game") kept changing the art all the way down a wheel scroll: the pointer never moved, but the browser re-hovers whatever the scroll brings beneath it, each `mouseenter` restarted the timer, and every pause between wheel ticks let it fire. The fix is the rule from the section above, applied to scrolling: **pointing is the pointer itself moving.** Take the target from `pointermove` and ignore events whose `movementX` and `movementY` are both 0 (the re-hover after a scroll or a layout change reports none); a delegated listener on the grid reading `closest('[data-id]')` replaces a handler per item.

**How it was found, in one run:** scroll the page with real wheel events twice, once with the pointer resting over the grid and once parked in an empty margin, with a `PerformanceObserver` on `long-animation-frame` collecting each long frame's `scripts` (their `invoker` and `sourceFunctionName`). Margin: no long frames even at 4x CPU slowdown. Over the grid: every long frame carried React's `performWorkUntilDeadline`, 120 to 160 ms each. So scrolling was free and hovering was not, and the cost was rendering, not layout or paint. The A/B of where the pointer rests is what separates the two; a frame-time number alone would have blamed the list.

**And why each change was so dear:** the pointed-at id lived in the app shell's state, so every change re-rendered every mounted screen (25 ms a pass, 130 ms slowed), and the hook that turned the id into art kept its own state there too, so one change was three or four passes. A value that one component shows belongs in a small store that component reads (`useSyncExternalStore`), and a hook with internal state belongs in the component that draws its result, not in the shell. After both: zero long frames in every run, the pointer over the grid or not.
