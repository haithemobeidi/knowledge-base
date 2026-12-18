---
stack: [css, web, animation, dom]
kind: gotcha
last_verified: 2026-12-18
---

# A rise-in animation inflates scrollHeight until it lands: judge overflow by offsetTop

**One-liner:** words that surface by rising a few pixels (`translate: 0 8px` to `0`) count toward their scroll container's `scrollHeight` while they are still low, so an "is there more below?" check run as they appear says yes, shows a fade, and takes it back when they land: a visible flash on every switch. Transforms move what you see, not the layout: measure the last word's `offsetTop + offsetHeight` inside a positioned container instead.

*Playmoir's Home hero, 2026-12-18: pointing at a game card swapped the line, and its second line appeared under a fade that then cleared (the founder: "a slight lag for the text to appear and the fold to disappear").*

## Why

- A transformed element's painted box adds to its scroll container's scrollable overflow in Chromium, so `scrollHeight` grows by the rise while the transition runs.
- `offsetTop` and `offsetHeight` come from layout, before transforms. Make the container `position: relative` so it is the words' `offsetParent`; then `last.offsetTop + last.offsetHeight` is where the text ends, scrolled or not, mid-animation or not.
- Re-checking on `transitionend` only shortens the flash; it still shows for the length of the entrance.

## Related

- [scroll-progress-as-a-css-variable.md](./scroll-progress-as-a-css-variable.md): another scroll measurement driving a visual.
