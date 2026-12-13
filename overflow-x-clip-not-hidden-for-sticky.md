---
stack: [css, mobile-web, web]
kind: gotcha
last_verified: 2026-12-13
---

# One element sticking out sideways makes a phone zoom the whole page out; `overflow-x: clip`, not `hidden`, fixes it without breaking `sticky`

**One-liner:** a mobile browser fits the page's *widest* content into the viewport, so one wide element zooms everything out. `overflow-x: hidden` on both `html` and `body` stops that but turns `body` into a scroll container, which unsticks every `position: sticky` section. `overflow-x: clip` on both clips without creating a scroll container.

*Playmoir's website, 2026-10-02 (`apps/landing/src/styles/base.css`).*

```css
/* fallback where clip is unknown: hidden on body alone */
body { overflow-x: hidden; }
@supports (overflow: clip) {
  html, body { overflow-x: clip; }
}
```

Still find the element that sticks out (it is usually a decoration with a negative margin or a 100vw width plus a scrollbar); clipping hides the symptom on purpose, so the page can't be widened by the next one either.

## `overflow: hidden` is still scrollable by script; `clip` is not (2026-11-29)

*Playmoir's phone mock: an iPhone frame whose screen box was `overflow: hidden`.* One `scrollIntoView({ block: 'center' })` on a list row scrolled **every** scrollable ancestor, the hidden box included: the whole phone screen slid up and the off-screen sheets parked below it came into view. `hidden` only hides the scrollbar; the box is still a scroll container, so `scrollTop`, `scrollIntoView` and `focus()` all move it. `overflow: clip` makes it not a scroll container at all. Use `clip` on device frames, shells and anything that must never move; or scroll the one container you mean by hand (`box.scrollTo(...)`), never `scrollIntoView`.

## A sticky element's `top` is measured inside the scroller's padding (2026-11-29)

A month header with `position: sticky; top: 112px` in a scroller with `padding-top: 120px` (room for a floating bar) pinned at **232 px**, not 112 (measured with `getBoundingClientRect`). The sticky view rectangle is the scrollport inset by the scroll container's padding, so the padding adds to `top`. Subtract it (`top: 0` landed the header right under the bar), or put the padding on an inner wrapper instead of the scroller.

## A sticky footer's `bottom: 0` sits inside the padding too, and a translate on it flashes a scrollbar (2026-12-08)
The same padding rule holds at the bottom: a sticky foot with `bottom: 0` stops at the scroller's padding edge, leaving a 16 to 20 px strip under it with content scrolling through. Use `bottom: -<padding-bottom>`. Separately, an entrance animation that translates that foot (or any last child) a few pixels down creates scrollable overflow for as long as it runs, so a scrollbar gutter flashes in and out: animate the foot without the translate (opacity, or a translate up). Playmoir desktop 2.0, the composer sheet.

## A box that folds shut cuts the focus ring of anything as wide as it; cut the fold's axis only (2026-12-13)

*Playmoir desktop 2.0: an entry row whose lower part opens with a `grid-template-rows: 0fr → 1fr` collapse.* The inner box had `overflow: hidden`, which the collapse needs top and bottom. The fields and buttons inside were `width: 100%`, so their edges sat exactly on the box's edges (measured: both 248 to 941), and the app's focus ring (`outline: 2px; outline-offset: 3px`, 5 px outside the element) lost its left and right sides on every field, and its left and bottom on the first button. It read as "the border is cut off".

**Fix:** cut one axis. `overflow-x: visible; overflow-y: clip` is legal (when both values are `visible` or `clip` neither is converted, unlike `visible` beside `hidden`), keeps the fold, and lets the ring paint sideways. The ring of the last control still meets the bottom cut, so give that control a few pixels of padding below it inside the box. `overflow-clip-margin` is not the tool here: it widens the cut on every clipped side, so a closed row would show a sliver of its hidden content.

Two smaller things from the same hour: a component's own `outline: none` on a text field silently lost to the app-wide `html[data-ui] :focus-visible` rule (higher specificity), so the double ring had been there all along; and a functional test walk passed 22 of 22 with the ring cut, because nothing on its list looked at edges. A cut edge is measurable (the control's box plus its ring against every cutting ancestor, then an 8x crop), so it belongs on the tester's list, not only on the owner's eyes.
