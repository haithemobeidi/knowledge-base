---
stack: [react, dom, ui]
kind: gotcha
last_verified: 2026-12-11
---

# An element removed from under a still pointer never fires mouseleave: derive "still pointed" from the data

**One-liner:** hover state built from `mouseenter` / `mouseleave` goes stale when the hovered element is removed while the cursor stays put (a card the user dismissed with its own button, a list item deleted by a sync): no `mouseleave` fires, and nothing new fires `mouseenter` until the pointer moves. Treat the pointed item as valid only while it is still in the rendered list (`pointed && items.some(i => key(i) === key(pointed))`), and fall back to the resting state otherwise.

*Playmoir desktop 2.0, Home, 2026-12-07: after "Let it go" removed a postcard, the hero above kept showing the game that had left the shelf. Fixed in one line; tester-proven.*

## The reverse: an element uncovered under a still pointer DOES get mouseover (2026-12-08)
Closing an overlay uncovers whatever lies under a pointer that has not moved, and the browser fires `mouseover` / `mouseenter` on it. A hover-intent UI reads that as the user pointing: Playmoir's Home swapped its hero to the uncovered card and the card's buttons jumped 45 px, right after a sheet closed. Guard: after a close, ignore hover until a `pointermove` with real movement (a few pixels). Found with per-frame instrumentation; by eye it looked like a random flicker.

## A click that acts on the last hover does nothing for a tap (2026-12-10)
A handler that acts on whatever the last hover pointed at (`pointermove` sets `at`, the click reads `at`) does nothing for a tap, or for a click that arrives with no move before it. Derive the target from the click's own coordinates. Tests miss this: `el.dispatchEvent(click)` after a synthetic move never sees it, and never sees anything covering the element either. Test with real input (CDP `Input.dispatchMouseEvent`) and check `document.elementFromPoint` at the spot first. (Playmoir desktop 2.0, the game page's arc.)
