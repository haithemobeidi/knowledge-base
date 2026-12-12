---
stack: [css, web, ui]
kind: gotcha
last_verified: 2026-12-11
---

# Gradient-filled text cannot carry a useful text-shadow: test captions on a white image

**One-liner:** text filled with a gradient (`background-clip: text; color: transparent`) has no solid glyph for a `text-shadow` to sit under: the gradient is the element's background, painted before the shadow, so a dark shadow darkens the fill instead of outlining it. Over a bright image the caption simply vanishes. Captions over arbitrary images need solid light text, a dark shadow and a strong shade behind them.

*Playmoir desktop 2.0, 2026-12-08: a shimmering caption over game art read fine on dark covers and disappeared on a bright one.*

## The check
Test every caption over arbitrary images on a plain white image as well as the pretty ones. Keep gradient text for surfaces whose background you control.
