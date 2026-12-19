---
stack: [css, web, design-systems, prototyping]
kind: gotcha
last_verified: 2026-12-18
---

# Short generic class names collide when one page loads many feature stylesheets: prefix them per feature

**One-liner:** a page that composes a dozen per-feature stylesheets (a no-build HTML mock, or any app without CSS Modules) breaks silently when two features pick the same short class name. The word-by-word reveal animation styled `.w` (each word a span, invisible and blurred until its parent gets `.surfaced`); a calendar later used `.w` for a week cell, so the whole calendar rendered blurred. A `.more` dot picked up a "Keep reading" button's padding the same way. Nothing errors, and the symptom shows up far from the cause. Prefix every feature's classes (`cal-week`, `cal-more`) or scope them under the feature's root (`.mem-cal .w`); keep unprefixed names for the shared language only (`.glass`, `.btn`).

*Playmoir's redesign mock, 2026-11-29: plain HTML, about twelve stylesheets on one page, no build step.*

## Why it is easy to miss

- The later stylesheet's rule doesn't need to win: the reveal's `.w { opacity: 0; filter: blur(6px) }` simply also applied, because nothing else on the calendar cell set those properties.
- It looks like a rendering bug (a blurred calendar), so the first guesses are GPU, backdrop-filter or a stuck transition, not a name.

## How to find one fast

Search the stylesheets for each class on the misbehaving element: `grep -n "\.w\b" screens/*.css`. Two features answering means a collision. DevTools' Styles pane shows the same, rule by rule, with the file each came from.

## The fix

- A feature prefix on every class a feature owns. The mock renamed the calendar's to `cw` / `cp` / `cmore`; a full word (`cal-week`) reads better later.
- Or a scope: write the feature's rules under its root element, so a short name can't leak out or in.
- With a build, CSS Modules or `@scope` do this mechanically. A no-build mock needs the convention, written into its README.

## A shared utility loses to a component's later declaration at equal specificity (2026-12-11)
A gradient text shimmer (`background-clip: text; color: transparent`) defined as a shared class in an early-loaded stylesheet drew as plain solid text on one surface and worked on another: the component's own `color`, declared later at the same specificity, won. Check the computed `color` is `transparent` on every surface that uses it, not merely that the class is applied, and scope the utility under the app's root (`html[data-ui] .x`) so it wins wherever it lands. Caught over CDP before the user saw it.

## Before adding a class, grep it

The same trap in a real app whose features each ship a stylesheet into one global cascade (found 2026-12-18): a new card was given a class name that an older, unrelated line in another feature's stylesheet already used. That sheet loaded later, so the card silently wore the line's padding, radius and font size. No error, no failing test; the card only looked a little tight. Two habits catch it:

- Search the whole source for the name before you use it (`rg "the-new-class"`), not only the file you are in. A hit under another component means pick another name.
- When a new element is "a card like the others", compare its computed padding, radius and font size with a sibling's in the running app. A difference you did not write is another rule reaching it.
## Related

- [[measure-the-rendered-mock-not-its-css]]: the cascade hides what an element really gets; measure it.
