---
stack: [css, web, focus, accessibility]
kind: gotcha
last_verified: 2026-12-17
---

# A root-scoped focus ring outranks a component's own "outline: none"

**One-liner:** an app-wide `html[data-ui='rd'] :focus-visible { outline: ... }` (specificity 0,2,1) beats a component's `.rd-search input { outline: none }` (0,1,1), and a focused text input always matches `:focus-visible`, so every search pill drew a second ring inside it while the pill's own `:focus-within` ring showed too. Name the override with the same root: `html[data-ui='rd'] .rd-search input:focus-visible { outline: none; }`.

*Found 2026-12-17 in Playmoir's redesign, on the in-game overlay's Index field; the same rule had been drawing the inner box in the Library's and Memoir's search fields since they were built.*

## Why it hides

- **Specificity, not order.** The root's attribute selector adds a class's weight, so the global rule wins over any single-class component rule however late that rule comes in the cascade.
- **Text inputs always show focus-visible.** Chromium treats any focused element that takes typing as keyboard-focused, so a mouse click on the field shows the ring too, and nobody tabbing through sees anything unusual.
- **It reads as a style, not a bug.** A rectangle inside a rounded pill looks like a design choice in a quick look; it surfaced only when a screenshot was zoomed.

## The fix

- Scope the override with the same root as the global rule, so it is at least as specific, and keep the wrapper's `:focus-within` ring as the one focus sign.
- Precedent for the pattern: the app already did this for its plain text field (`html[data-ui='rd'] .rd-field:focus-visible { outline: none; }`). When a global focus rule exists, every component that draws its own focus needs an override of the same weight.
- Check it by reading computed styles in the running page (`getComputedStyle(input).outlineStyle` after focusing), not by reading the stylesheet.

## Related

- [crisp-small-round-ui-in-chromium.md](./crisp-small-round-ui-in-chromium.md): small round controls in the same engine.
