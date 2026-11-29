---
stack: [css, chrome, web-platform, debugging]
kind: gotcha
last_verified: 2026-11-14
---

# A rejected `mask-image` computes to `none` with no warning, so the element shows unmasked

**One-liner:** a `radial-gradient()` whose radius mixes a percentage with a length inside `calc()` is invalid in Chrome, and when a `mask-image` value is invalid the declaration is dropped silently: the element renders with no mask at all, which usually looks like a hard cut where a soft fade was meant. The build passes, there is no console message, and a mock written with plain percentages looked right. Put the geometry on the box instead, use `closest-side`, and read `getComputedStyle(el).maskImage` after any mask change.

*Playmoir, social track (playmoir.com hero), 2026-11-14. Verified in Chrome by reading the computed style: the broken value gave `mask-image: none`.*

## What happened

A hero halo was masked with a radial gradient whose size was written as:

```css
mask-image: radial-gradient(ellipse 50% calc(100% - 60vh - 14vh), #000, transparent);
```

The second radius mixes a percentage with viewport lengths inside `calc()`. Chrome rejected the whole value. The computed style showed `mask-image: none`, so the halo was not faded at the edge of its section and showed a hard cut there. Nothing in the build or the console flagged it, and the HTML mock (which used plain percentages) had looked correct, so the fault only appeared in the real page.

## The mechanism

CSS drops a declaration it cannot parse and falls back to the property's initial value. For `mask-image` that is `none`, which is a perfectly valid, visible state (an unmasked element). So an invalid mask fails open and quietly, unlike a syntax error that breaks a build.

## The fix and the rules

1. **Move the geometry onto the box.** Size and place the element with `top` / `bottom` (where `calc()` is fine), so the mask only needs a gradient that fills the box.
2. **Use `ellipse closest-side`** for the gradient's size instead of computed radii.
3. **After any change to a mask, read it back:** `getComputedStyle(el).maskImage`. A value of `none` where you wrote a gradient means the declaration was rejected.
4. **A mock that passes does not prove the production value is valid**, if the two were written differently. Check the computed value in the page that ships.

## Related

- [cursor-torch-reveal.md](./cursor-torch-reveal.md): a radial-gradient mask driven by pointer position.
- [gradient-scrim-mach-bands-and-8bit-residue.md](./gradient-scrim-mach-bands-and-8bit-residue.md): another way a gradient that is "right in the CSS" reads wrong on screen.
- [measure-the-rendered-mock-not-its-css.md](./measure-the-rendered-mock-not-its-css.md): read the rendered result, not the source.
