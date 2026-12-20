---
stack: [animation, react, web, testing]
kind: gotcha
last_verified: 2026-12-20
---

# An entrance that waits for "N stable frames" waits a different time on every monitor: measure readiness in milliseconds

**One-liner:** "the content has stopped arriving" tested as "the count was the same for two frames" means 33 ms at 60 Hz and 16 ms at 120 Hz, while the data it is waiting for arrives on the clock; test it as "nothing new for T milliseconds", with a cap.

*Playmoir desktop, 2026-12-20: a screen remounted after an error replays its staggered entrance (items held clear, then rising one after another). The screen is mounted from nothing, so its items arrive as its queries return: 2 at mount, 5 some 25 ms later, 17 by about 100 ms. The first cut released the entrance after two consecutive frames with an unchanged item count. On the development machine's 120 Hz screen that was 16 ms: the rise began with 2 of 17 items in, and the other 15 appeared at full opacity partway through. It looked fine at a glance and passed a first check; a per-frame sample of the item count beside the entrance's phase showed it at once. Changed to "no new item for 120 ms, 500 ms at most": 17 of 17 in before the rise, which began about 245 ms after the mount, just as the cross-fade above it ended.*

## Why frames are the wrong unit

`requestAnimationFrame` fires once per display refresh. A frame count is therefore a duration that changes with the monitor, the laptop's power mode, and whether the tab is throttled. The thing being waited for (a local query, a decode, a fetch) does not speed up when the display does. A wait tuned on a 60 Hz panel halves on a 120 Hz one and falls under the data's arrival time; tuned on 120 Hz it doubles on 60 Hz and adds a visible pause.

The same trap hides in any "wait two frames for layout to settle" or "poll on rAF until stable" helper that is really waiting for work, not for paint.

## The shape that holds

```js
const QUIET_MS = 120, MAX_MS = 500;
const began = performance.now();
let changed = began, count = stamp();          // stamp(): number the items, return how many
const wait = () => {
  const now = performance.now();
  const arrived = stamp();
  if (arrived !== count) { count = arrived; changed = now; }
  if ((count > 0 && now - changed >= QUIET_MS) || now - began >= MAX_MS) rise();
  else requestAnimationFrame(wait);
};
requestAnimationFrame(wait);
```

- rAF is still the polling tick (cheap, and it stops when the page is hidden), but the decision is made on `performance.now()`.
- **One signal for the whole screen.** Every item is held at the entrance's first frame by one attribute on the screen's root and released together. Gating items one by one makes the early ones start ahead of the late ones, which is the defect in another form.
- **A cap, always.** On a slow disk the content may take longer than anyone should stare at an empty screen. What arrives after the cap simply appears, as it would at a cold start.
- A real readiness signal from the screen itself (its queries have resolved) beats inferring it from the DOM, where one exists. A generic wrapper that brings back any screen does not have one, which is when the quiet-period test earns its place.

## How to see it

Sample every frame, from just before the trigger: the entrance's phase, the number of items present, and the first item's opacity. The bug is the item count still climbing after the phase has flipped. It cannot be seen by checking the end state, and it is easy to miss by eye because the late items land inside the motion.

## Related

- [animation-keyed-to-creation-not-content.md](./animation-keyed-to-creation-not-content.md): key an entrance to readiness, with a deadline. This is that rule's unit of measure.
- [a-travelling-shape-must-follow-its-target-every-frame.md](./a-travelling-shape-must-follow-its-target-every-frame.md): content that settles after mount.
- [keep-a-layout-still-across-content-reserve-the-room.md](./keep-a-layout-still-across-content-reserve-the-room.md): the stagger's order.
- [hidden-tab-timers-slow-to-one-a-minute.md](./hidden-tab-timers-slow-to-one-a-minute.md): the clock is not steady either once the page is hidden.
