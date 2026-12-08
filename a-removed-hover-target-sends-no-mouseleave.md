---
stack: [react, dom, ui]
kind: gotcha
last_verified: 2026-12-07
---

# An element removed from under a still pointer never fires mouseleave: derive "still pointed" from the data

**One-liner:** hover state built from `mouseenter` / `mouseleave` goes stale when the hovered element is removed while the cursor stays put (a card the user dismissed with its own button, a list item deleted by a sync): no `mouseleave` fires, and nothing new fires `mouseenter` until the pointer moves. Treat the pointed item as valid only while it is still in the rendered list (`pointed && items.some(i => key(i) === key(pointed))`), and fall back to the resting state otherwise.

*Playmoir desktop 2.0, Home, 2026-12-07: after "Let it go" removed a postcard, the hero above kept showing the game that had left the shelf. Fixed in one line; tester-proven.*
