---
stack: [web, javascript, dom, css]
kind: gotcha
last_verified: 2026-12-14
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

## The same call inside a test helper fakes a scroll bug (2026-12-14)

A CDP test harness's `click(element)` helper did `element.scrollIntoView({ block: 'center' })` and then clicked the element's centre. The step under test was "open an item, go Back, the list is where you left it": the tester set the scroller to 150, clicked a first-row cover through the helper, came Back and read 0. Reported as a FAIL. The list had kept its place perfectly; the helper had centred the first-row item, which scrolled the list to 0 before the click was ever sent. Read from the helper's own source, then re-run with coordinates only: 2600 and 7000 both kept to the pixel.

**In a harness, a helper that scrolls is a helper that edits the state under test.** Compute the click point from `getBoundingClientRect()`, confirm with `document.elementFromPoint(x, y)` that the point is inside the element you mean, and click there; scroll the container yourself, on purpose, when the target is off screen. Give the same rule to any agent you brief ("do not use a helper that calls scrollIntoView"), because it will reuse an older script.

The same run had a second false reading of the same family: "the art showing" was read as the last image among all *shown* layers of a cross-fading stack. When the top layer has no image (a plain sky), that reads the layer underneath, which is still mounted while it fades. Read state from the top layer itself.

## When `scrollIntoView` is still fine

When the page itself is the only scroller, or when moving every ancestor is what you want (jumping to an anchor in a document).
