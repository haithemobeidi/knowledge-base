---
stack: [android, compose, svg, graphics, vectordrawable]
kind: gotcha
last_verified: 2026-11-28
---

# Porting an SVG brand master to Android: the bounding-box gradient is not corner to corner, and fill-then-stroke with one gradient leaves a seam

**One-liner:** (1) An SVG gradient over a shape's own box (`objectBoundingBox`, `x1=0 y1=0 x2=1 y2=1`) becomes an exact plain linear gradient by starting at the box's top-left and running along `d = (1/2w, 1/2h)` scaled by `1/|d|²`. On a non-square box the end is **not** the bottom-right corner. (2) Painting a shape as a fill and then a stroke with the same gradient leaves a faint seam on Android's renderer; build the outline once with `getFillPath` and paint a single fill.

*Playmoir Android (track `android`), 2026-11-28. The derivation, the Kotlin and a test that recomputes the ends from the path data (curve extrema included) are in `PlaymoirLogo.kt` (`shimmerEnds`) and `BrandMasterTest`. The seam was measured by pixel sampling on the emulator.*

## 1. The bounding-box gradient

**Why corner to corner is wrong.** In the box's unit space the colour at a point is `(u + v) / 2`. Its lines of equal colour therefore run parallel to the box's **other** diagonal. A user-space gradient from corner to corner has equal-colour lines square to its own direction, which matches only when the box is square. On a wide text run the correct end sits well below the text.

**The conversion.** Start at the top-left. Let `dx = 1/(2w)`, `dy = 1/(2h)`, `n = dx² + dy²`. The end is `(left + dx/n, top + dy/n)`. On a square box this is the bottom-right corner. The same numbers serve an Android `VectorDrawable`, Compose `Brush.linearGradient` and CSS.

**Test it.** A unit test that recomputes each gradient's ends from the path data (use the curve's extrema, not just its control points) keeps the port from drifting from the master.

## 2. Fill then stroke with the same gradient

Painting a shape as a fill and then a stroke, both with the same gradient, left a faint seam along the stroke's inner edge: two to four colour levels. Flat colours hide it.

- **Measured** by sampling one row across the edge on the emulator: steps of 1 inside, then a 4-level jump at exactly half the stroke width in.
- **Fix:** build the outline once, `android.graphics.Paint.getFillPath` with a `FILL_AND_STROKE` paint, and paint one fill. No seam, and partial opacity no longer needs an offscreen layer.
- A `VectorDrawable` with the same fill and stroke gradients measured **clean on the device**. So check on the renderer you ship; do not assume either way.

## Related

- [gradient-scrim-mach-bands-and-8bit-residue.md](./gradient-scrim-mach-bands-and-8bit-residue.md): other gradient artefacts found by sampling pixels.
- [partial-coverage-edges-half-over-half.md](./partial-coverage-edges-half-over-half.md): partial coverage over stacked layers.
