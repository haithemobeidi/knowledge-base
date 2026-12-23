---
stack: [css, tailwind, react]
kind: gotcha
last_verified: 2026-12-23
---

# One long path stretches a folding panel: `break-words` does not shrink a grid column, `overflow-wrap: anywhere` does

**One-liner:** a panel that folds by `grid-template-rows: 0fr → 1fr` has one automatic column, and its smallest width is the longest unbreakable word inside. `overflow-wrap: break-word` breaks that word only when drawing, not when the column is sized, so a long path or command widens the whole page. Use `grid-template-columns: minmax(0, 1fr)` and `overflow-wrap: anywhere`.

*LLM Hub, 2026-12-23: an agent's thinking, with long commands in it, stretched the window. Fixed, then measured in Chromium at 1700, 1000 and 520 px with a 500-character path: nothing ran over.*

## Let one block be wider than its column

To let a block in a centred text column use the free room to its right, make the scrolling list a size container (`container-type: inline-size`) and give the block

```css
width: max(100%, min(50cqw + 50% - 24px, 1200px));
```

`100%` is the column, `100cqw` the list: half of each reaches from the column's left edge to the list's right edge, less a margin. It keeps its left edge under its label and never gets narrower than the column.
