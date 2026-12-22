---
stack: [react, css, lists, pages, motion]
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

## Whole pages: the last-commit snapshot (2026-12-22)

*Found on Playmoir (desktop, a first run's pages): one page at a time, each arriving as the last leaves, no animation library. Measured over the debug port: two pages in the DOM for about 500ms after a change, then one; a header drawn outside the wrapper never moved.*

The same recipe when the thing leaving is everything a component draws, so there is no list to keep it in. A wrapper keyed on a page id holds the previous commit's children:

```tsx
function Turn({ id, children }) {
  const [shown, setShown] = useState(id);
  const [gone, setGone] = useState(null);                     // { id, node }
  const last = useRef(children);
  if (shown !== id) { setGone({ id: shown, node: last.current }); setShown(id); }
  useLayoutEffect(() => { last.current = children; });        // what the last commit drew
  useEffect(() => {
    if (!gone) return;
    const t = setTimeout(() => setGone(null), 500);            // a clock, not transitionend
    return () => clearTimeout(t);
  }, [gone]);
  return <>
    {gone && <div key={gone.id} className="page is-out" inert>{gone.node}</div>}
    <div key={id} className="page">{children}</div>
  </>;
}
```

- In the render that first sees a new `id`, `children` is already the new page; only the ref still has the old one. Reading a ref during render is deliberate here, and a lint rule for it will complain: say so in a comment.
- The keys keep the leaving page's DOM and its components' state: its div is the same keyed node, now drawing the snapshot.
- **Arrival is the stylesheet's**: `@starting-style { .page { opacity: 0; translate: 0 14px; } }`. No class to flip in.
- **Hold the state the id depends on above the wrapper.** A page that owns a hook whose state should turn the page (a sign-in going from its offer to its wait) changes its content in place one commit before anything can turn. The hook moved up to the host and the id became `signin:<state>`.
- A change that should not turn the page stays out of the id: a wait going stale after 30 seconds changed its words in place, so its Cancel button kept the keyboard's focus.
- Two changes inside the 500ms drop the first leaving page at once. Left as it is: not met in ordinary use.

## Related

- [editing-in-place-inside-a-filtered-list.md](./editing-in-place-inside-a-filtered-list.md): the row that leaves when it should not.
- [filter-a-card-board-with-flip-on-the-web-animations-api.md](./filter-a-card-board-with-flip-on-the-web-animations-api.md): many cards moving at once.
