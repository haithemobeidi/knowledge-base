---
stack: [css, flexbox, web]
kind: gotcha
last_verified: 2026-12-11
---

# A percentage width in an `align-items: flex-start` column can collapse to its content: stretch the child

**One-liner:** in a column flex container with `align-items: flex-start`, a child sized `width: min(100%, 680px)` came out exactly as wide as its own content (133 px, the width of its heading text), and only grew when longer buttons appeared in it. Give that child `align-self: stretch` (or `width: 100%` on a wrapper) so it takes the column's width, and let `max-width` do the capping.

*Playmoir desktop 2.0, the game page's emotional arc, 2026-12-10: measured over CDP before and after the fix.*

## Why (a hypothesis, not traced in the spec)
The likely cause is that the percentage had nothing definite to resolve against while the row was sized to its content, so it behaved like `auto`. Whatever the exact rule, the fix holds: in a `flex-start` column, a child meant to fill the line must be told to stretch.
