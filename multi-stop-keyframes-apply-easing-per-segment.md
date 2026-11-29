---
stack: [css, animation, motion-design]
kind: gotcha
last_verified: 2026-11-29
---

# A keyframe animation with several stops eases into and out of every stop, so the motion pauses mid-way

**One-liner:** `animation-timing-function` applies to each segment between keyframes, not across the whole animation. An ease-out curve on a `0% → 10% → 100%` animation decelerates almost to a stop at 10%, then sets off again, so the motion visibly holds and floats. Split the effect into one animation per property, each a single segment with its own curve (or `linear` where the stops already shape it), and run them together.

*Playmoir's redesign mock, 2026-11-29: a "ghost echo" on hovered covers (a blurred copy drifting outward and fading). The founder: "it like pauses before the animation finishes, so it shows the initial ghost and then it kinda floats for a sec and then dissipates".*

## What was wrong

One animation moved and faded the copy: transform and opacity in the same keyframes, with stops at 0%, 10% and 100% and the app's ease-out curve. Each segment got the whole curve, so the drift almost stopped at the 10% stop, exactly where the fade peaked.

## The fix that measured smooth

Two animations on the same element, started together:

```css
.cover:hover::before {
  animation: echo-drift 1100ms cubic-bezier(0.25, 0.5, 0.4, 1) forwards,   /* transform, one segment */
             echo-fade  750ms linear forwards;                              /* opacity: 0 -> .58 at 10% -> 0 */
}
```

The drift has one segment, so its curve runs once, end to end. The fade keeps its stops but is linear, so nothing decelerates at them. Frame-by-frame captures showed no hold.

## Also

A curve that front-loads its motion (an "Ethereal" ease-out that does most of its travel in the first fifth) can make a short effect read as nothing at all; the same mock needed a gentler custom curve before the echo was visible.

## Related

- [[motion-design-token-system]], [[verify-motion-frame-by-frame]].
