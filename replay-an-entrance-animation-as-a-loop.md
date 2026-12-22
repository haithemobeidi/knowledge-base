---
stack: [css, animation, web]
kind: pattern
last_verified: 2026-10-02
---

# Replaying an entrance animation by re-mounting blinks: replay with a loop that starts and ends at rest

**One-liner:** an entrance animation starts from nothing (opacity 0, off-position), so "play it again" by re-mounting or re-adding the class makes the element vanish for a frame and pop back. A replay has to be its own animation that **starts and ends on the resting state**, run with the Web Animations API over the finished CSS one; a second trigger while it runs lets it finish rather than restarting.

*Playmoir's website logo, 2026-10-02 (`apps/landing/src/sections/Mark.jsx`).*

## The pattern

- The page-load arrival stays a CSS animation (from nothing to rest).
- The replay (hover, tap) is a different motion: from rest, away, back to rest. For the logo, the two echo triangles fold forward into the solid one while it softens, then peel back out.
- Run it with `element.animate(keyframes, { duration })` on each piece; keep the returned `Animation` objects.
- Re-trigger while running: if an animation is in flight, do nothing (or queue one more), never cancel it mid-way, which jumps.

Because both ends are the resting frame, there is no instant where the element is absent, and nothing depends on the CSS animation's state.

## Leaving a CSS loop without a snap (2026-12-21)

*Found on Playmoir (desktop): a waiting button's icon ran an infinite opacity loop on three shapes; when the wait gave up, the class came off. Verified frame by frame over the debug port (about 100 frames): with the hand-off below, each shape's first frame after the change equals its last frame before (0.831 / 0.821 / 0.899 on both sides), then the visible one only rises to 1, its largest step 0.008.*

A CSS keyframe loop cannot be eased out of. Take its class away and the property goes straight to its resting value; a CSS transition does not start from wherever the loop had it. The hand-off that works:

1. **Just before** the state change that removes the class (in the same handler, not in an effect after the commit), read each element's `getComputedStyle(el).opacity`. It sees the running animation.
2. Start `el.animate([{ opacity: now }, { opacity: rest }], { duration, easing })` from that value. Script animations outrank stylesheet animations, so they take over on that frame while the loop still runs underneath.
3. Change the state. The class and its loop go; the script animation carries on.
4. No `fill`. When it ends, the element is on the stylesheet's resting value, which is where the animation finished.

- Read it in an effect instead and the class is already gone: the computed value is the resting one and the snap has happened.
- **Transforms stay on a CSS transition.** Those do reverse from where they are when the class goes. Only the looped property needs the script.
- An element that should disappear with the state (an echo sliding back under its parent) holds its strength for the length of the slide, `[{ opacity: now }, { opacity: now }]`, and is released once it is covered.
- Scale the duration by the app's motion setting and skip the hand-off at zero.
- A new loop started inside the hand-off's few hundred milliseconds shows the held values for its first frames (the script animations still outrank it). Cancel them at the press if that matters.

## Related

- `animation-keyed-to-creation-not-content.md`, `exit-animation-props-captured-at-unmount.md`.
