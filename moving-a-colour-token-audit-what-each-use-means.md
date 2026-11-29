---
stack: [design-system, css, theming, tokens]
kind: pattern
last_verified: 2026-11-19
---

# Before moving a colour key in a design system, audit what each use of the token means, and give a fixed brand mark its own token

**One-liner:** a colour token names a role as well as a value. Before you change what a key points at, list every use and what it means there: a key reused for a different meaning (a "note" colour used only for warnings) drags that meaning along. And a fixed brand mark must not read the themeable accent token, or per-item and per-user accents recolour the logo.

*Playmoir desktop (track `desktop`), 2026-11-19, during the Twilight brand move. The two outcomes are the `--caution` and `--brand` tokens in the desktop's CSS.*

## 1. The key that meant something else

Desktop's `--note` (yellow) was used only for **warnings**. The plan was to move the "note" key to periwinkle. Doing that would have turned every warning periwinkle, because the code asked for "note" and meant "warning".

- **Fix:** add a new key, `--caution`, for the warning meaning, and move `--note` separately.
- **Method:** search every use of the token first, write down what each one means, and split the key whenever two meanings share it.

## 2. The mark that follows the theme

A brand mark that reads the themeable accent token changes colour whenever the accent changes: per-game accents and the user's own choice recolour the logo.

- **Fix:** give the mark its own token (`--brand`) that the theme engine **never writes**. The accent can then change freely.
- The rule is structural: the fixed value lives where no theming code has write access.

## Related

- [material-tier-glassmorphism-tokens.md](./material-tier-glassmorphism-tokens.md)
- [brand-colour-check-stock-palettes-and-the-apps-own-legend.md](./brand-colour-check-stock-palettes-and-the-apps-own-legend.md)
- [n-copies-of-truth-drift-guard.md](./n-copies-of-truth-drift-guard.md)
