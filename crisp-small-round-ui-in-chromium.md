---
stack: [css, chromium, webview2, tauri]
kind: gotcha
last_verified: 2026-12-14
---

# Small round UI that renders crisp in Chromium at 1x: four traps on one nav

**One-liner:** a 44px accent circle sliding in a floating glass nav looked "off to the right", "flat on the sides" and "aliased". Four separate causes, each found by measuring pixels in the running app (CDP `getBoundingClientRect` and screenshot pixel values), not by eye.

Found on Playmoir's desktop 2.0 nav, 2026-12-02 (WebView2, 1x DPI). Related: `partial-coverage-edges-half-over-half.md` (a darkening layer clipped at the same edge as the art).

## 1. A centred element on a half pixel blurs everything inside it

`top: 50%; transform: translateY(-50%)` (and auto-margin centring) lands on x.5 whenever the window and the element differ by an odd number of pixels. An element that is its own compositor layer (here: `backdrop-filter`) then draws its whole content half a pixel off, so every icon and edge goes soft. Fix: measure and place it on a whole **device** pixel in a layout effect (`Math.floor(((innerHeight - h) / 2) * dpr) / dpr`), again on resize and when the element resizes.

## 2. `left: 8px` on an absolute child is measured inside the parent's border

The flex items were centred across the content box; the absolutely positioned indicator was placed from the padding edge, inside the 1px border. Result: exactly one border-width to the right (items at x 34, indicator at 35). Fix: centre it the same way the items are, `left: calc(50% - width/2)`.

## 3. A 1px bright highlight on a small circle steps round the arc

An `inset 0 1px 0 rgba(255,255,255,.35)` highlight traces the top of a 44px circle one pixel row at a time; Skia blends those edge pixels in sRGB, so a thin bright line on dark reads as stair steps. The founder called the whole circle aliased. Dropping the line (keeping the soft fill and glow) fixed it; a rebuilt "smooth" version with a rim and a gradient light was rejected as too glowy and embossed. Avoid thin bright arcs on small round elements; for a brand mark, rasterise in linear light instead (Playmoir `features/brand/smoothRaster.ts`).

## 4. Gradients faded inside `border-radius` plus an outside `box-shadow` leave a dark seam

Making every background layer fade to transparent just inside the radius (to soften the edge) exposed a one-pixel ring darker than both sides: an outer `box-shadow` glow paints only outside the border box, so the boundary pixel had neither the fill nor the glow. Fold the glow into the same gradient stack (an element twice the size, every layer continuous across the old edge) if you need both.

## How to judge

Read the edge pixels across the shape (a row of values climbing from background to fill), and check the element's rect for fractional values. A 10x zoom makes every small shape look stepped, so it cannot settle the question on its own.

**A screenshot taken at a higher scale is a re-render, not a zoom (2026-12-14).** `Page.captureScreenshot` with a `clip` whose `scale` is 8 (or a device-scale override) asks the browser to draw the page again at 8x. Vectors, text and CSS shapes come out perfect at any scale, so that picture proves the DRAWING (the right path, the right colour, nothing clipped) and says nothing about the pixels the user sees at 1x. Six small line icons looked flawless in a scale-8 capture; the capture to judge aliasing by was the scale-1 one. To look closely at the real pixels, capture at scale 1 and enlarge that image without smoothing (nearest neighbour), or read the edge pixel values out of it as above.
