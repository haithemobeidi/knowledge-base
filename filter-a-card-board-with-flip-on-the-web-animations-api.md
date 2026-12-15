---
stack: [javascript, css, animation, web, dashboards]
kind: technique
last_verified: 2026-12-15
---

# Filter a card board smoothly with FLIP on the Web Animations API: five details decide whether it glides or blinks

**One-liner:** to make ~200 cards glide when a filter changes (staying cards slide to their new place, leaving ones fade where they stood, new ones rise in), measure every card, change the DOM, measure again, and play each card from its old position to `transform: none` with `element.animate()`. No library. What makes it look right is five details: read each rect *before* cancelling its running animation, turn leaving cards into absolute "ghosts" *inside their own scroll container*, give delayed animations `fill: 'backwards'`, animate only cards near view, and reserve the scrollbar's room with `scrollbar-gutter: stable`.

*The cross-project board (vibe-harness dashboard), 2026-12-12. Verified frame by frame: every animation paused and stepped to 90 ms, 220 ms and the end, screenshots compared; counts checked against the raw data.*

## Why not View Transitions or a library

Same-document View Transitions work in every engine now, but each card needs its own `view-transition-name` and gets its own snapshot, and WebKit has reports of slow restyling with many named elements. AutoAnimate animates the children of one parent, and a board is five parents. Hand-rolled FLIP is about 100 lines and touches only `transform` and `opacity`.

## The loop

```js
function flip(bodies, mutate) {
  const first = new Map();
  for (const body of bodies) for (const el of body.children) {
    first.set(el, el.getBoundingClientRect());        // 1. read FIRST, mid-flight included
    el.getAnimations().forEach(a => a.cancel());       // 2. then cancel
  }
  const { entered, leaving } = mutate();               // reorder / insert; leaving still in the DOM
  for (const el of leaving) toGhost(el, first.get(el)); // 3. ghosts stop taking room
  for (const body of bodies) for (const el of body.children) {
    const f = first.get(el), l = el.getBoundingClientRect();
    if (!near(f) && !near(l)) continue;                 // 4. off-screen: no animation
    if (!f || entered.includes(el)) el.animate(
      [{ opacity: 0, transform: 'translateY(10px)' }, { opacity: 1, transform: 'none' }],
      { duration: 300, delay: 110, easing: EASE, fill: 'backwards' });   // 5. backwards
    else el.animate([{ transform: `translate(${f.left - l.left}px, ${f.top - l.top}px)` }, { transform: 'none' }],
      { duration: 380, easing: EASE, fill: 'backwards' });
  }
}
```

## The five details

1. **Read the rect before cancelling.** `getBoundingClientRect()` includes the transform of a running animation, so reading first means a second filter click mid-glide starts every card from where the eye sees it. Cancel first and the cards jump to their unanimated spot, then animate from there.
2. **Ghosts live inside the scroll container, not in an overlay.** A leaving card becomes `position: absolute` at its old place *within its own column* (`top = rect.top - column.top + column.scrollTop`; the column is `position: relative`). An overlay at `position: fixed` escapes the column's clipping, so a half-scrolled card fades out drawn over the column header. Absolute ghosts take no room, so the others close the gap while it fades. Remove it in `onfinish` and `oncancel`.
3. **`fill: 'backwards'` on anything with a delay.** Without it, a staggered card sits at its *new* place (and fully visible) during its delay, then jumps back to animate. With it, the first keyframe holds through the delay.
4. **Only animate what is near view.** Measuring 200 rects is cheap; 200 animations are not, and nobody sees the ones scrolled away. Skip a card whose old and new rects are both outside its column's visible area (plus a small margin), and remove off-screen leavers at once.
5. **`scrollbar-gutter: stable` on each scrolling column.** A filter that shrinks a column below its height removes the scrollbar *after* the ghosts are gone, the content gets wider, and every card's text reflows on the last frame: a visible jump right when the motion should be settling. Reserving the gutter keeps the width constant (the same rule as [keep-a-layout-still-across-content-reserve-the-room.md](./keep-a-layout-still-across-content-reserve-the-room.md)).

## Also worth doing

- **Keep the element when only its content changes.** Reconcile by key; when search marks or a count change, replace the element's children, not the element, or it can't glide.
- **Hover with the `translate` property, FLIP with `transform`.** The two compose, so a hovered card's lift doesn't fight a running FLIP.
- **Numbers count to their new value** (a 300 ms eased tween) instead of jumping; the column header then moves with its cards.
- **Reduced motion keeps the fades and drops every translate and scale** (opacity 0 to 1 in about 150 ms), and the speed multiplier from [motion-mock-harness.md](./motion-mock-harness.md) scales every duration and delay so the reviewer can watch at 4×.

## Verify it

`document.getAnimations()` right after the click returns every card's animation: pause them all, set `currentTime` to a few values, screenshot each ([verify-motion-frame-by-frame.md](./verify-motion-frame-by-frame.md)). The scrollbar reflow above showed only on the comparison between the 220 ms frame and the final one.

## In React: one layout effect owns the page's motion (2026-12-14)

The loop above is for a page you render yourself. In React the DOM has already changed by the time you can look, so "first" has to be remembered, and detail 1 (read before cancelling) takes one more step. What worked for a library of 412 covers in rooms:

- **Keep every mover's RESTING place from the last settle in a ref**, in page coordinates (its rect minus the scroller's rect, plus `scrollTop`), so a scroll between two changes means nothing. Re-read it on resize (a `ResizeObserver`), or the next glide starts from places that no longer exist.
- **One `useLayoutEffect`, keyed on "is this screen showing" and the list itself, decides what the settle is**: an *arrival* when the screen has just become visible (what is on screen rises in on a stagger), or a *glide* when the list changed while visible. Never both: two effects each animating `translate` on the same element fight.
- **Do not cancel in the effect's cleanup.** Keep the running animations in a ref, and at the top of the next run: measure with them still applied (where the eye sees things), cancel them, measure again (the new resting places). A mover caught mid-flight was seen at `last resting place + (seen - new resting place)`; glide from there. Cancel-then-measure made every cover jump to rest before a second change moved it.
- **Two commits in one flush need a hold.** A visit that also flips a filter (a link that opens the list pre-filtered) commits twice before paint: once for "now visible", once for the filter. Without a flag the first commit plays an arrival of the wrong list and the second a glide from it. The code that flips the filter sets `hold`; the first settle then moves nothing and the second is the arrival.
- **Glide what was near the viewport, pop in the rest.** An item that was in sight travels to its new place, on or off screen; one that is new to the page, or comes from far down it, pops in where it lands. Nothing leaves with a ghost here: a removed cover is simply gone, which read fine next to the glides.
- Use the `translate` and `scale` properties for FLIP when the item's own hover uses `transform` on a child; and remember an element whose component hot-reloads with a different number of hooks throws, so reload the page after changing the hook itself.

## Scrolling to the selected row while the list glides (2026-12-15)

A list that glides and also keeps its selected row in view has two effects reading the same row. The glide starts in a layout effect; the scroll runs after it and asks "is the row on screen?" with `getBoundingClientRect()`. The glide has already put the row back at its OLD place, so the rect says "yes, in view", nothing scrolls, and the row then travels out of sight. Seen as: clear a filter with an old day open, and the reader shows March while the list shows December.

Measure where the row RESTS, not where it is drawn: `row.offsetTop - scroller.scrollTop`, with the scroller `position: relative` so it is the row's `offsetParent`. Layout offsets ignore `transform` and `translate`. Verified by clearing a filter and a search with a far-down row open: it ended inside the list both times.

Key the glide on what the list HOLDS (its ids joined), not on the array: a background sync hands over a new array with the same rows, and re-running the effect for it cancels an arrival that is still playing.

## Related

- [clip-path-shared-element-morph.md](./clip-path-shared-element-morph.md): FLIP for one element changing shape (a card opening into a sheet), and why its hand-offs must overlap.
- [quiet-hover-expressive-click.md](./quiet-hover-expressive-click.md)
