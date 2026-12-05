---
stack: [css]
kind: gotcha
last_verified: 2026-12-05
---

# Two silent CSS selector traps: `all: unset` inherits `pointer-events: none`, and `:last-of-type` counts tags, not classes

**One-liner:** `all: unset` sets `pointer-events` back to inherit, so a button inside a click-through container (`pointer-events: none` with `> * { pointer-events: auto }`) inherits none and takes no clicks or hover: re-declare `pointer-events: auto` after it. And `.item:last-of-type` matches the last element of that TAG, not of that class, so in a button holding three `span.item` and a trailing `span` label it matches nothing: take the last of `querySelectorAll('.item')`, or give the label another tag.

*Playmoir desktop, 2026-12-05. Both failed silently: the captures stack computed `pointer-events: none` beside a dock computing `auto` (found by a tester comparing computed styles), and a click handler that looked up `.rd-snap:last-of-type` found nothing and did nothing.*

## How to catch them

Neither throws. Check computed `pointer-events` on the element that "ignores" the mouse, and log the result of the selector a handler depends on before suspecting the handler.
