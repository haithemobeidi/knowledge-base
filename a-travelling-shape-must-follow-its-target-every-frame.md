---
stack: [web, animation, react, flip, ui]
kind: gotcha
last_verified: 2026-12-12
---

# A shape that travels to another element's box must follow that box every frame: aimed once, it lands where the element no longer is

**One-liner:** In a hand-over animation (a button growing into a sheet, a shared-element morph, a FLIP), the destination is another element's box, and that box is not fixed: the element changes size a beat after it mounts (a restored draft's banner, an attached image, fields that arrive async) and the page under it may be scrolling. Measure the target once at the start and the shape lands a step away from the real thing, and for the length of the cross-fade the user sees two of it. Drive the shape with a `requestAnimationFrame` loop that re-reads the target's box each frame.

## Where it was found, and how it was verified

Playmoir, 2026-12-12, the composer on the redesigned game page: a "Create entry" button grows as a glass shape into the composer sheet while the sheet waits unseen, then the sheet fades in under the shape and the shape fades out (about 290 ms of overlap). A tester's DOM checks passed (one shape, right classes, final box matches on the game they used). The founder then said: "it loads a form and then another form looks like it loads on top of it ... looks like 2 different forms loading", and asked for a frame-by-frame recording.

The recording settled it. Per animation frame, log the travelling shape's box and opacity, the real element's box and opacity, and the scroll position; run a screencast beside it. On a game with nothing extra in the form the two boxes differed by 0px on every edge. On a game with a restored draft and an attached capture the sheet grew from 539 to 623px in the first 43 ms after mounting, while still invisible; the shape kept its 539px target, and the page's own scroll then moved the sheet, so the two outlines sat 84px apart for all 71 frames of the overlap. An older surface that had been signed off had the same fault at 14px, too small to have been noticed.

After the fix: 0px on all three surfaces, on every frame where both are visible.

## Why "measure once" fails

- **Content settles after mount.** Anything read from storage or the network (a draft, an image's intrinsic size, a list) lands in a later frame than the element's first layout. The element is often hidden during exactly that time (it is waiting for the shape), so nothing looks wrong until the hand-over.
- **The page moves.** If the surrounding page scrolls or lifts to make room, a destination expressed in the page's frame is stale as soon as the ride starts. Pre-subtracting the ride's distance works only while the ride's own target does not change, which it does when the element's height does.
- **A cross-fade hides nothing.** Two translucent sheets a few pixels apart read as two objects. A hard cut at the hand-over would hide a small mismatch; a fade shows it for its whole length.
- **Spot checks pass.** "The final box matches" is true on the data where the element does not change size. The failing case needs content that arrives late.

## The fix

The Web Animations API cannot retarget a running animation's keyframes, so the shape is drawn by hand:

```js
function growShape(parent, from, to /* () => Box | null */, landed) {
  const g = makeShape(parent), t0 = performance.now();
  let target = to() ?? from, landedAt = null, frame = 0, gone = false;
  const step = (now) => {
    if (gone) return;
    target = to() ?? target;                       // the element's box as it is NOW
    const f = Math.min(1, (now - t0) / DURATION), e = ease(f);
    place(g, mix(from, target, e));                // lerp from the button to the moving target
    if (f >= 1) {
      if (landedAt === null) { landedAt = now; landed(); }
      const k = Math.min(1, (now - landedAt) / FADE);
      g.style.opacity = 1 - k;                     // still following while it fades
      if (k >= 1) { gone = true; g.remove(); return; }
    }
    frame = requestAnimationFrame(step);
  };
  frame = requestAnimationFrame(step);
  // A hidden window runs no frames: land and remove on timers too.
  setTimeout(() => { if (landedAt === null) { landedAt = performance.now(); landed(); } }, DURATION + 120);
  setTimeout(() => { gone = true; cancelAnimationFrame(frame); g.remove(); }, DURATION + FADE + 240);
}
```

- `ease` is the same cubic-bezier the CSS uses, as a function (Newton's method on x is a dozen lines).
- `to()` reads the target by on-screen rectangle when nothing transforms it (it is at rest while it waits), which also picks up the page's scroll for free. While the target itself is mid-transform, read layout offsets instead: a rectangle includes the transform.
- The reverse journey (the sheet shrinking into the button) can stay a plain keyframe animation when its destination is a button that does not change size; add the page's remaining ride to the destination once.
- Keep the timers ([[animation-cleanup-needs-a-timer-not-only-the-finish-event]]): a hidden or throttled window never calls the frame callback.

## How to check one

1. Log both boxes and both opacities every frame for the whole animation, and record a screencast.
2. Over the frames where both are visible, report the largest difference on each edge. It should be 0 to 2px.
3. Run it on content that arrives late (a draft, an attachment), from a scrolled page, and on a surface believed to be fine, for comparison.

Related: [[clip-path-shared-element-morph]], [[filter-a-card-board-with-flip-on-the-web-animations-api]], [[gate-coupled-transition-layers-on-one-readiness-signal]].
