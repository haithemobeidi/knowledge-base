---
stack: [web, react, focus, scroll, animation, ui]
kind: gotcha
last_verified: 2026-12-13
---

# A field that takes focus as it mounts makes the browser scroll to it at once: focus with `preventScroll`, and read "where was the reader" before anything mounts

**One-liner:** `autoFocus` (and a plain `.focus()` in an effect) asks the browser to bring the field into view. If the field mounts off screen inside a scroller, the scroller jumps to it in a single frame. On a page that animates its own scroll to the new element, that jump both snaps the view and corrupts any "scroll position to return to" that is read after the mount. Focus with `{ preventScroll: true }`, let the page do its own ride, and capture the reader's scroll position in the click handler.

## Where it was found, and how it was verified

Playmoir, 2026-12-12, the redesigned game page. "Create entry" mounts a composer at the top of a column and the page glides to show it, then glides back to where the reader was when the composer closes. A tester found that with the page scrolled 700px or more down, opening the composer snapped the page to the top and Escape left it there; from 350 or 500px it worked.

Nothing in the app's own scroll code explained a dependence on the starting position, so the tester logged every animation frame: `scrollTop`, `scrollHeight`, the column's `min-height`, which elements existed, and `document.activeElement`. The log showed it in two lines: at +38 ms `scrollTop` went from 700 to 198 in one frame, and in that same frame focus moved to the composer's `<textarea>`. From 500px the composer was already partly on screen, so the browser had no reason to scroll, which is why only the far positions failed. The code that recorded "where the reader was" ran after the mount, so it recorded 198.

After the fix: largest single-frame change 25px from 700 and 22px from 1000 (a smooth ride), and Escape returns to the exact pixel.

## Why it is easy to miss

- **It only happens when the field mounts off screen.** Every test from the top of the page, and every test where the new element lands in view, passes.
- **The jump looks like your own scroll animation misbehaving.** The glide then starts from the wrong place and "creeps" the last few pixels, so the symptom reads as a bug in the easing or the target maths.
- **The restore fails silently.** A return-to position captured in an effect or a layout effect is captured after the browser has already moved; it is a valid number, just the wrong one.
- **`scrollHeight` is a red herring.** The page had also changed height in the same beat, which looked like the cause and was not.

## The fix

```tsx
// Not: <textarea autoFocus />
useEffect(() => {
  textRef.current?.focus({ preventScroll: true });
}, []);
```

and, independently:

```ts
// In the click handler, before any state that mounts or unmounts things:
const from = scroller.scrollTop;
open({ ..., returnTo: from });
```

Either alone fixes the visible fault; keep both. The second also covers anything else that moves the scroll before your animation starts (content leaving the page and the browser clamping the scroll, scroll anchoring, a late image).

## How to check one

Log per frame: `scrollTop`, `scrollHeight`, and `document.activeElement` (tag and id), from just before the action until the animation ends, starting from several scroll positions including ones where the new element is far off screen. Report the largest change in `scrollTop` between two consecutive frames. A smooth ride is a few tens of pixels per frame; a focus jump is hundreds, in the frame where the active element changes.

Related: [[a-travelling-shape-must-follow-its-target-every-frame]] (the same page, the same method: log per frame before changing anything), [[animation-cleanup-needs-a-timer-not-only-the-finish-event]].
