---
stack: [css, animation]
kind: gotcha
last_verified: 2026-12-02
---

# `animation-fill-mode: both` keeps the end state and outranks later state rules, so a leave transition never runs

**One-liner:** an entrance keyframe with `both` (or `forwards`) holds its final values after it finishes, and animated values sit above normal declarations in the cascade, so a later rule like `[data-leaving] { opacity: 0 }` does nothing. Use `backwards`: it applies the first keyframe before the animation starts and lets the element's own styles take over after it ends.

Found writing a toast that springs in with a keyframe and fades out with a transition (Playmoir desktop 2.0, `redesign/shell/dialogs.css`, 2026-12-02); caught by reasoning before it shipped, and the tester then saw the toast fade in from opacity 0 and leave on time.

Related: `multi-stop-keyframes-apply-easing-per-segment.md`.
