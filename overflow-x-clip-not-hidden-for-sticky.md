---
stack: [css, mobile-web, web]
kind: gotcha
last_verified: 2026-12-11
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
