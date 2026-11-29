---
stack: [compose, android, graphics]
kind: gotcha
last_verified: 2026-11-20
---

# A blurred glow in Compose gets cut to a hard rectangle twice: by `Modifier.blur` and by a plain alpha fade

**One-liner:** `Modifier.blur` clips its output to the element's own box, and fading with `Modifier.alpha` renders the element into an offscreen buffer of the layout size, which crops again. Draw the glow as its own copy in a box about three blur radii wider, with `BlurredEdgeTreatment.Unbounded`, and fade it with `graphicsLayer { compositingStrategy = ModulateAlpha }`.

*Playmoir Android (track `android`), 2026-11-20. Seen on the emulator on the onboarding logo (`PlaymoirLogo.kt`, 2026-11-19). The first fix (Unbounded alone) did not clear it, because the caller's alpha cropped the glow again.*

## Symptom

A soft glow behind a logo showed straight edges where the blur should have faded out: a visible rectangle the size of the element.

## The two clips

1. **Blur inside the element's own box.** The blurred pixels spread past the element, but the layer is clipped at the element's bounds, so the glow stops at a hard line.
2. **Alpha fade.** A composable faded with `Modifier.alpha` renders off-screen at its layout size, then is composited. Anything outside that size, including the blur's spread, is cropped. Fixing clip 1 alone does not help while a caller still fades the element this way.

## The fix

- Put the glow copy in its **own box**, sized with `requiredSize` about three blur radii wider than the shape, so the blur has room.
- Let it draw outside its parent: `wrapContentSize(unbounded = true)`.
- Blur it with `BlurredEdgeTreatment.Unbounded` so the edge is not clamped.
- Fade it with `graphicsLayer { compositingStrategy = CompositingStrategy.ModulateAlpha }`, which applies alpha per draw and needs no buffer, instead of `Modifier.alpha`.
- Check the **whole chain**: an alpha on any ancestor can crop it again.

## Related

- [partial-coverage-edges-half-over-half.md](./partial-coverage-edges-half-over-half.md): the same `CompositingStrategy` knob the other way (a fading element's shadow arriving late, and when Offscreen is the right choice).
- [edge-to-edge-scrim-paints-over-your-bleed.md](./edge-to-edge-scrim-paints-over-your-bleed.md)
