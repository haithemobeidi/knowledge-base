---
stack: [css, html, web]
kind: gotcha
last_verified: 2026-12-12
---

# A class that sets `display` beats the `hidden` attribute: the "hidden" panel shows

**One-liner:** `hidden` works only through the browser's own stylesheet (`[hidden] { display: none }`), and any author rule that sets `display` on the same element wins over it. A side panel styled `.drawer { display: flex }` stayed on screen, empty, while its `hidden` attribute was set. Put `[hidden] { display: none !important; }` at the top of the stylesheet once, and `hidden` means hidden everywhere.

*The cross-project board mock, 2026-12-12: a dark strip down the right of the page turned out to be the closed detail panel. A sibling sheet with no `display` rule hid correctly, which is what made it confusing.*

## Why it happens

The attribute carries no special power: it is a user-agent style of ordinary specificity, and author styles beat user-agent styles. So it holds only on elements whose own CSS never sets `display`, which is exactly the elements that don't need a layout. The first time a hideable element becomes a flex or grid container, it stops hiding.

## The fix

```css
[hidden] { display: none !important; }
```

It is the one place `!important` is the right tool: it restores the attribute's meaning instead of fighting one rule. The alternative, a `.is-open` class that sets `display`, works too, but then the markup and the script have two ways to say "hidden".

## How to spot it

An element you hid by script still takes up room or still catches clicks, and its `hidden` attribute is set in the inspector. Check its computed `display`.

## Related

- [css-visibility-visible-escapes-a-hidden-ancestor.md](./css-visibility-visible-escapes-a-hidden-ancestor.md): the other way something "hidden" stays visible.
