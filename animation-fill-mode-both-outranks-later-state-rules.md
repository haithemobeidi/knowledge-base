---
stack: [css, animation]
kind: gotcha
last_verified: 2026-12-11
---

# `animation-fill-mode: both` keeps the end state and outranks later state rules, so a leave transition never runs

**One-liner:** an entrance keyframe with `both` (or `forwards`) holds its final values after it finishes, and animated values sit above normal declarations in the cascade, so a later rule like `[data-leaving] { opacity: 0 }` does nothing. Use `backwards`: it applies the first keyframe before the animation starts and lets the element's own styles take over after it ends.

Found writing a toast that springs in with a keyframe and fades out with a transition (Playmoir desktop 2.0, `redesign/shell/dialogs.css`, 2026-12-02); caught by reasoning before it shipped, and the tester then saw the toast fade in from opacity 0 and leave on time.

## Second cost: a stacking context on every filled element (2026-12-08)
An entrance animation that ends on `filter` or `transform` and holds it with `both` keeps a stacking context on every element it ran on. In a form whose rows each animated in, a pop-up inside one row was drawn under the rows below it, whatever its own `z-index`. Give the row the pop-up lives in a `z-index` above its siblings (or end the animation on `none` and use `backwards`). Playmoir desktop 2.0, the composer's @ list.

Related: `multi-stop-keyframes-apply-easing-per-segment.md`.
