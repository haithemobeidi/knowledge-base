---
stack: [web, javascript, dom, css]
kind: gotcha
last_verified: 2026-12-11
---

# `scrollIntoView()` scrolls every scrollable ancestor, the page included: inside a nested scroller, scroll the container yourself

**One-liner:** `element.scrollIntoView()` (with any `block` / `inline` option) scrolls *all* the element's scrollable ancestors until it is visible, the document included. Inside an app shell that is itself a box on a page (a fixed-size window div, a list with `overflow: auto`), revealing a row in the list also shifted the whole page by 134 px, and the shell slid out from under the pointer. Use a scoped helper instead: measure the element against its own scroller and call `scroller.scrollTo(...)`, which moves that one box and nothing else.

*Playmoir's redesign mock, 2026-11-29: a 1440 × 1220 "window" div inside a taller page, with scrolling lists inside it.*

## The helper

```js
// Scroll `el` into view inside `box` only. `scale` is any CSS transform scale on the box (1 if none):
// getBoundingClientRect is in scaled pixels, scrollTop is not.
function scrollInto(box, el, { block = 'nearest', smooth = true, scale = 1 } = {}) {
  const b = box.getBoundingClientRect(), r = el.getBoundingClientRect();
  let dy = 0;
  if (block === 'center') dy = (r.top - b.top - (b.height - r.height) / 2) / scale;
  else if (r.top < b.top) dy = (r.top - b.top) / scale;
  else if (r.bottom > b.bottom) dy = (r.bottom - b.bottom) / scale;
  if (dy) box.scrollTo({ top: box.scrollTop + dy, behavior: smooth ? 'smooth' : 'auto' });
}
```

The same with `left` / `width` for a horizontal strip. Every call site in the mock moved to it, and the page stopped moving.

## When to call it: in an effect keyed on the state that renders the row (2026-12-10)
A scroll aimed at a row that the same state change renders must run in an effect keyed on that state, after React commits, not in a `requestAnimationFrame` queued by the code that set the state: the frame can fire before React commits the batched update, so the row is not in the DOM yet. The game page lit an older entry 2,000 px off screen when Home's arc jumped to it; the same jump from the Index worked only by timing luck. Fix: keep the target in state (`landing`) and scroll in `useEffect(..., [landing, all])`. Tester-proven. This corrects the rAF advice in `webview2-react-render-traps.md` Trap 8 for anything React renders.

## When `scrollIntoView` is still fine

When the page itself is the only scroller, or when moving every ancestor is what you want (jumping to an anchor in a document).
