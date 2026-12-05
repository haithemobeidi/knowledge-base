---
stack: [css, react, layout, ui]
kind: technique
last_verified: 2026-12-05
---

# A part of the screen that moves with its content: reserve the room, never position it by what is there

**One-liner:** anything placed relative to content that varies (a column sitting on a shelf whose captions are 1 to 3 lines, a card whose third line is optional, a hero whose headline wraps differently per game) moves when the content changes. Give the varying part a fixed height for its largest case (`height: calc(1.45em * 3)` on a clamped note, `min-height` in em on an optional line, an empty slot where a state has nothing to say), or measure the tallest variant once and pin to it; never let a state choose its own position.

*Playmoir desktop, 2026-12-03 to 12-05. The founder's rule after seeing it: "i want the location of the interface to be static ... so when stuff is created it still is in the same place whether you have the session or images or not."*

## Three cases, one cause

- **A column on top of a shelf.** The reminders dock sat on the shelf, and the shelf's height followed its covers' notes (clamped at 3 lines, often 1). The dock moved with what you had written, and sat 60px lower on a first-day screen whose covers had no note at all. Fix: the note keeps the height of its most lines at every window size (3, 2, 1 by breakpoint), and the first day's covers carry the same empty note element. Measured after: the dock at the same pixel in both states.
- **Hover buttons over vertically centred text.** A card with no third line centred its name lower, right where its hover buttons rise. Reserve the optional line's room with `min-height` in em so every card's text sits in one place.
- **A hero that swaps games.** Pin its top for the tallest game it can show: render every candidate as hidden copies in the flow of an inner box (one `ResizeObserver` on that box hears any copy change) inside a 0px-tall `overflow: hidden` wrapper. `visibility: hidden` alone still counted in the scroll container's `scrollHeight` (5,094 vs 1,220), and an index-based entrance stagger counted the copies' items, delaying the real ones by seconds: stagger by the live element's own index.

## The tempting wrong fix

When one state looks empty or lopsided, it is tempting to move a part for that state only (centring a dock on a first-day screen). Fill the gap instead (more content, ghost slots), so the part is where it will be once content arrives.
