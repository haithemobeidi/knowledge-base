---
stack: [web-animations, javascript, web, prototyping]
kind: gotcha
last_verified: 2026-12-03
---

# Remove a flight element on a timer as well as on `finish`: a late finish event leaves a stray copy over the page

**One-liner:** a shared-element "flight" (a cloned cover animated from one spot to another with `element.animate()`, then removed in `onfinish`) can be left on the page when the finish event comes late. In a headless Edge run the animations read `playState: "finished"` with `currentTime` seconds past their duration, `onfinish` had not run, and the clones sat on top of the window. Make cleanup idempotent and call it from `onfinish` **and** from a `setTimeout` just after the duration.

*Playmoir's redesign mock, 2026-12-03, the cover flight into a game page. Seen in headless Edge driven over CDP; the cause (when Chromium delivers finish events in that state) is not verified, the fix is.*

## The fix

```js
const ms = 380;
let over = false;
const end = () => { if (over) return; over = true; el.remove(); done && done(); };
el.animate(frames, { duration: ms, easing, fill: 'forwards' }).onfinish = end;
setTimeout(end, ms + 120);
```

`fill: 'forwards'` is what makes a missed cleanup visible: the clone holds its last frame (often the full-size image) forever.

## Notes

- Three runs in a row were clean after the change; before it, a stray clone showed up in some runs and not others.
- A hidden tab slows timers too ([hidden-tab-timers-slow-to-one-a-minute.md](./hidden-tab-timers-slow-to-one-a-minute.md)), so the timer is a backstop, not a promise; it only has to beat the user's next look.
- Count leftovers in tests: `document.querySelectorAll('.flyer').length` after the flight should be 0.
