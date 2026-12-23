---
stack: [dom, react, ui, web]
kind: gotcha
last_verified: 2026-12-23
---

# A layout shift between mousedown and mouseup silently eats the click

**One-liner:** The DOM fires `click` on the **nearest common ancestor** of the mousedown target and the mouseup target — so a button that moves between press and release never receives its click, no handler fires, no error appears, and the symptom reads as "I had to click it twice," which is exactly the shape people write off as user error because the second press always works.

## The mechanism

`click` is synthesized from a press-release pair. If the element under the cursor at release is not the element that was pressed, the event resolves to their closest shared ancestor — typically a container with no handler. Nothing throws. Nothing logs. The button's `onClick` simply doesn't run.

Any layout change during the ~100ms a human press lasts can cause it: content above the button unmounting or changing height, an image loading, a list row arriving, an animation reflowing.

## The trap that MANUFACTURES it: blur-committed forms

Forms that save a field on blur create this deterministically:

1. The user presses "Done" (or any button).
2. The press blurs the active field → **the blur handler is the save**.
3. The save changes state that renders ABOVE the button (in the observed case: the saved edit cleared an AI summary line, which unmounted and slid every control up by its height).
4. Release lands on whatever now occupies the button's old position → click resolves to the common ancestor → discarded.

Properties that make it evil to diagnose: it reproduces **only when the vanishing content existed** (entries without a summary behaved perfectly), and **never on the second press** (the layout already shifted), so every retry "proves" it works.

## The fix

**Geometry must not move while any pointer could be down on a control.** Don't debounce the click or move the save — freeze the layout:

- Hold the vanishing/changing content at its pre-interaction value for the duration of the mode that has live buttons (e.g. freeze a summary line at its pre-edit text while edit mode is open; re-sync on exit). The same freeze covers the reverse case — new content arriving mid-press.
- Fold the mode's enter/exit into one setter so the freeze and its release can't drift apart.
- Residual shifts are fine **below** the lowest interactive element, or when nothing clickable sits in the moved region — the rule is about what's above/under live controls, not about never reflowing.

## How to recognize it from a bug report

"I had to click twice," "the button ignored me once," "maybe I missed it lol" — combined with any state that saves on blur or any content that loads/clears near the button. Before blaming focus handling or event propagation, ask: *what changed height above that button between press and release?*

## The reverse: an overlay removed on pointerdown hands the click to what lies under it (2026-12-08)
Close a backdrop on `pointerdown` and it is gone by `pointerup`, so the click lands on whatever was under it, and opens or toggles it. Close backdrops and scrims on `click`. An overlay that wakes on any input (a screensaver-style dim) should swallow the click that woke it (`onClickCapture` with `preventDefault` and `stopPropagation`) and keep catching clicks through its fade-out. See also `overlay-lifts-pointer-events-children-must-follow.md`. Playmoir desktop 2.0.

## The same family: one button takes another's place under the pointer (2026-12-23)

Nothing moves, and the click still goes wrong. A dialog shows a running job with "Stop" and "Hide"; when the job finishes the row becomes one primary button, right-aligned, exactly where "Hide" was. A press already on its way to "Hide" lands on "Browse your library" and navigates away. Keeping the layout still (see [keep-a-layout-still-across-content-reserve-the-room.md](./keep-a-layout-still-across-content-reserve-the-room.md)) is what puts the new button under the pointer, so the two rules have to be applied together.

What worked (Playmoir desktop, the catch-up dialog; mocked and measured headless, then built):

- **A short guard on the arriving button.** Stamp the time the state changed (in an effect on the view) and ignore its `onClick` for about 450 ms. Do it in the handler, not with `disabled`: a disabled style (lower opacity) on a button that has just appeared reads as a blink, and `disabled` also drops it from the tab order for that moment. The guard is about the press, so it stays on when motion is off.
- **Give the guard something to watch.** The owner asked for a tick on the button before its words; drawn in 300 ms and held, it covers the guarded beat, so the button never looks dead while it will not take a press.
- **The arriving button is whole from its first frame and keeps its final width.** Its words are in it from the start (so the width and the accessible name are right) and are only hidden by their own entrance animation's `backwards` fill during its delay. The resting CSS state is the finished one: words shown, tick at `opacity: 0`. Then motion off, a cancelled animation, and "after it played" are all the same state, with nothing to tidy.
- **Keep what the eye was on.** The count and the bar above the buttons are the same nodes through the run and its end; they read full instead of being swapped for a "done" picture. The first build swapped them for a lone tick in the reserved space, and the owner's verdict was "such an empty box".

A keyboard version of the same accident (a dialog opened by Enter puts focus on its first button) is in [radix-dialog-with-a-popover-list-inside.md](./radix-dialog-with-a-popover-list-inside.md), section 5.

## Related

- [[exit-animation-props-captured-at-unmount]] — sibling family: UI correctness bugs born at the mount/unmount seam.
- [[single-select-that-commits-cant-be-a-radio-group]] — sibling family: interaction semantics that betray the user at commit time.
