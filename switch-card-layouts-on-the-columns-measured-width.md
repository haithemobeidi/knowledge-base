---
stack: [css, react, layout, responsive]
kind: technique
last_verified: 2026-12-07
---

# Choose between card layouts by the cards' own column width, not a window breakpoint

**One-liner:** cards that share a row's leftover width shrink with the window (three 3:2 postcards were 365 px at 1920 wide, 205 at 1440 and 152 at 1280), so the switch between a roomy layout and a compact one belongs on **the measured width of the cards' own column compared with N × the card's minimum readable width**, not on a fixed window number. The window number goes stale the moment a neighbouring column or a margin changes: a 1440-wide window had room for three 297 px postcards while a "postcards from 1660" rule showed small covers and a half-empty row.

*Playmoir desktop 2.0, Home's Pick back up, 2026-12-06/07; tester-measured at a dozen window sizes, the switch flipping both ways on a live resize with no reload.*

## How

- Measure the column with a `ResizeObserver` and compare `clientWidth >= N * minCard + (N - 1) * gap` (here 3 × 280 + 2 × 16 = 872). The column's width does not depend on which layout it shows, so the answer cannot flip back and forth.
- Give the column every pixel the other parts no longer need at that size (here: when the captures moved off the right edge, the shelf ran to 44 px from the edge and its neighbour column took its narrowest width, which moved the switch from 1660 down to about 1388).
- When the compact layout leaves leftover room, fill it with something meaningful (a "View all" tile) or let the user see it; empty space "for nothing" reads as a bug.
