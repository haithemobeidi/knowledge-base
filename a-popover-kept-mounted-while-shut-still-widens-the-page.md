---
stack: [css, layout, web, react]
kind: gotcha
last_verified: 2026-12-14
---

# A popover kept mounted while shut still has its box: it can widen the page and give it a sideways scrollbar

**One-liner:** `opacity: 0` and `pointer-events: none` hide a popover, not its layout box; if it hangs past the page's edge while shut, the scroller's `scrollWidth` grows and a narrow window gets a horizontal scrollbar with nothing visibly sticking out.

## Where it was found

Playmoir's Library, 2026-12-14. The Filter sheet (470 px wide) stays mounted so it can ease out as well as in, absolutely positioned under its button. At 1684 px wide it fit. At 960 px the button sat at x = 710, so the shut sheet reached x = 1180, and the page's vertical scroller (`overflow-y: auto`, so `overflow-x` computes to `auto` too) grew a horizontal scrollbar. An 18-step tester walk passed, "the bar stays on one row" included; the scrollbar was seen only in a screenshot afterwards.

## The mechanism

Absolutely positioned boxes count toward their scroll container's scrollable overflow whether or not they paint anything. `visibility: hidden` does not change that either. Only `display: none` removes the box, and that costs the exit transition (unless you take on `transition-behavior: allow-discrete` and `@starting-style`).

## The fix

Place the popover against a parent as wide as the content, and clamp it inside:

```css
.sheet { position: absolute; top: calc(100% + 2px); left: clamp(0px, var(--sheet-x, 0px), calc(100% - 470px)); }
```

The opener sets `--sheet-x` to the button's `offsetLeft` when it opens. The containing block must be the wide parent: remove `position: relative` from the small wrapper around the button, so the sheet resolves against the bar. Shut or open, it can no longer leave the bar's width; on a wide window it still opens under its button.

Setting `overflow-x: hidden` on the scroller only hides the symptom, and clips the sheet when it is open at that width.

## Verify it

At the smallest supported window, with the popover shut and again open: the scroller's `scrollWidth === clientWidth`, and the popover's right edge is inside the content box. Put that in the walk; "does the bar fit" does not catch it.
