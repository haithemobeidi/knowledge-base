---
stack: [react, css, lists, motion]
kind: technique
last_verified: 2026-12-16
---

# A list row that leaves: keep it mounted in its old place, fold it, and drop it by a clock

**One-liner:** a row removed from the data is gone from the DOM in the same render, so it cannot animate out and everything below it jumps. Keep the leaving row mounted with a "leaving" mark, in the place it had, fold its height with `grid-template-rows: 1fr` to `0fr`, and remove it on a timer. Give the collapsing grid `grid-template-columns: minmax(0, 1fr)`, or one long line widens every row.

Built on Playmoir's "Recently deleted" list (2026-12-16) and proven in the running app.

## The recipe

1. **Merge, do not filter.** A small hook holds the rows it last showed. When the data drops one, it stays in the output marked `leaving`, inserted after the neighbour it sat under. Inserting by old index puts it in the wrong place as soon as two rows change at once.
2. **Fold with the grid, not `height`.** The row's wrapper is `display: grid; grid-template-rows: 1fr`, its one child has `overflow: hidden; min-height: 0`. `leaving` sets `0fr` with a transition. No measuring.
3. **Drop it by a clock**, slightly longer than the transition. `transitionend` may never fire (motion off, a hidden tab). See [animation-cleanup-needs-a-timer-not-only-the-finish-event.md](./animation-cleanup-needs-a-timer-not-only-the-finish-event.md).
4. **Enter with `@starting-style`.** In a paged list, the row that moves up from the next page unfolds as the removed one folds, so the list keeps its height.
5. Mark a leaving row `inert`, so it cannot be pressed twice.

## The trap

A grid's implicit column is `auto`, so a child with `white-space: nowrap` sets its width. One long title pushed every folding row past the card's edge. `grid-template-columns: minmax(0, 1fr)` on the collapsing grid stops it, and the ellipsis works again.

## Related

- [editing-in-place-inside-a-filtered-list.md](./editing-in-place-inside-a-filtered-list.md): the row that leaves when it should not.
- [filter-a-card-board-with-flip-on-the-web-animations-api.md](./filter-a-card-board-with-flip-on-the-web-animations-api.md): many cards moving at once.
