---
stack: [motion-design, ux, web, design-systems]
kind: technique
last_verified: 2026-12-20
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

## A hover that grows: the target holds still, the visual inside it grows (2026-12-20)

When a control does grow on hover (here a "now playing" chip under a nav rail, whose cover grows as the nav's icons do), three things keep it honest:

- **The button is a plain, fixed box.** It is the place and the hit area, and it is never scaled. The glass or card is a child inside it, and that child, or one part of it, takes the transform. The hover cannot drop as the thing changes size, the pointer never falls off it, and nothing beside it moves. Scaling the button itself is where hover flicker comes from.
- **The label hangs off the button, not off the part that scales**, at a whole-pixel `top` and `height`. Inside the scaled part its text is scaled and softened ([crossfade-luminance-gap-and-view-transitions.md](./crossfade-luminance-gap-and-view-transitions.md) has the same rule for a nav's labels). Centred with `top: 50%` and a `-50%` translate it lands on a half pixel whenever its host's height is odd: measured, a 75px chip put its label at 713.5 and both its text and its rim went soft.
- **Every hover state gets a class twin**: `.hov` beside `:hover` and `:focus-visible` in one `:is()`. A headless check can then force the state, and a mock can offer "point at it for me" at quarter speed. Still walk the real pointer across the box with trusted mouse moves, and pick the test points inside the rounded shape: the corners of a pill's bounding box are outside its ends, and a point there reads as a dropped hover that is not one (four "failures" in the first run of the check were exactly that).

Found in Playmoir's session chip, mocked three ways for the owner: the cover grows 1.1 inside its pill; the whole pill grows while the cover comes into focus from a soft, dim rest; the cover lifts out of the pill in 3D and leans to the pointer. The owner took the first, the quietest, for the reason this article gives, and because the chip's click already opens a page. Two costs showed in the other two and are worth knowing before proposing them again: a rest state that is soft and dim all the time reads as a blurry picture, not as a choice; and a part that lifts until it is flush with its container's rim reads as cut off, so clear the rim by a couple of pixels or stay inside it.

One trap met on the way: the chip could not be a child of the glass nav it hangs under. See Trap 11's "same family" note in [webview2-react-render-traps.md](./webview2-react-render-traps.md): a parent with its own `backdrop-filter` leaves a glass child nothing behind it to blur.
