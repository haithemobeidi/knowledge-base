---
stack: [css, ui]
kind: technique
last_verified: 2026-12-07
---

# A group drawn smaller with `transform: scale()` shrinks its caption too; counter-scale the caption

**One-liner:** scaling a group with `transform: scale(s)` scales everything in it, text included: a 13 px caption under a stack drawn at 0.66 reads as about 9 px. Keep the scale in a custom property and give the caption the inverse, `transform: scale(calc(1 / var(--s)))`, from its anchor corner (`transform-origin: 100% 0` for a caption under the group's right edge), so the group is small and its words are real size at every scale.

*Playmoir desktop 2.0, Home's captures stack, 2026-12-07; the founder: "the text is super tiny". Measured after: the caption's box was 19.5 px tall at both scales.*

Prefer this over dividing each font size and padding by the scale: one rule covers the text, the pill beside it and their spacing.
