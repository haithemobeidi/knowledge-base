---
stack: [tailwind, css]
kind: gotcha
last_verified: 2026-12-13
---

# Tailwind v4 spacing scales with the root font size: geometry your script computes needs px

**One-liner:** Tailwind v4 sizes are `calc(var(--spacing) * n)` with `--spacing: 0.25rem`, so an app whose root font is not 16px scales every step: at 14px, `w-9` is 31.5px (not 36px), `h-5` 17.5px (not 20px), `w-60` 210px (not 240px). Script that positions one element from another's size drifts. Size the elements your geometry depends on in px (`w-[36px]`), or measure both.

*Found 2026-12-13 in LLM Hub (`html { font-size: 14px }`): a rail marker centred on the active button with `offsetTop + (offsetHeight - 20) / 2` sat 2px high. A tester measured the button at 32px and the marker at 17.5px.*

## Why it hides

Everything looks proportionate, because every element shrank by the same 0.875. Only arithmetic that mixes a constant (the "20" for a marker you believe is 20px) with a measured size goes wrong, and by only a pixel or two.

## Fix

- Elements that script geometry depends on: arbitrary px values (`w-[36px] h-[36px]`, marker `h-[20px]`), so the constant in the code and the rendered size agree.
- Or measure both elements (`marker.offsetHeight`) instead of trusting a constant.
- A test that reads the numbers (`translateY` equals `offsetTop + (button − marker) / 2` within 1px) catches it; eyes rarely do.

Also: a mock written in px at a 16px root and an app at 14px differ in every Tailwind step; compare them in px, not in class names.
