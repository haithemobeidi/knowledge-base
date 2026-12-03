---
stack: [motion-design, ux, web, design-systems]
kind: technique
last_verified: 2026-12-03
---

# Keep hover quiet and give the expressive motion to the click: a lively hover fights the press and the transition

**One-liner:** if pointing at a card already plays a flourish (a ghost copy drifting up), the click stacks two more motions on it within a second: the press dips the card down, then the page transition moves it again. Three motions in different directions read as "the animation is off". Hover should only lift the card and ring it; the flourish belongs to the click, where it can be the transition itself, and the press should not dip.

*Playmoir's redesign, 2026-12-03. The founder: "the ghost goes up, the card goes down … maybe mouse over is just raising the card?"; ruled the split the same day.*

## What changed

| | Before | After |
|---|---|---|
| Hover | lift 10px + Twilight ring, then a glowing copy drifts up 48px and dissolves | lift + ring only |
| Press (`:active`) | dips to 6px | stays lifted |
| Click | the cover flies, or dissolves in place | the glowing copy rises out of the cover and dissolves while the page opens behind it |

## Why it is better

- **One gesture, one motion, one direction.** The click's ghost rising is the "memory leaving its cover"; the page appearing behind it reads as where it went.
- **Sweeping across a grid is calm.** A hover flourish fires for every card you pass; on a library of covers that is a trail of ghosts, and on a budget laptop it is work for nothing.
- **Hover means "this is clickable"**, and a lift says that already.

## How to spot it in your own UI

Record the click in slow motion (the mock's speed control at ¼, or a frame-by-frame capture, [verify-motion-frame-by-frame.md](./verify-motion-frame-by-frame.md)) and list every motion between pointer-in and the next screen. More than one direction in that second is the smell.
