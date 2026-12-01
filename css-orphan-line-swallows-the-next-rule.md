---
stack: [css, web-platform, debugging]
kind: gotcha
last_verified: 2026-12-01
---

# A leftover half of a CSS rule silently swallows the rule after it

**One-liner:** delete a rule's selector and opening line but leave its tail (`  color: var(--fg); font: ...; outline: none; }`), and the parser reads that orphan text plus the next rule's selector as one invalid prelude, so the **next** rule is dropped whole. No error, no console message, the file still "looks" fine; the victim is a rule you never touched. Count braces per stylesheet after any edit (depth must never go negative), and read `getComputedStyle` on anything that suddenly looks unstyled.

*Playmoir, ios track (the phone redesign mock), 2026-12-01. Found when a capture viewer showed no dark backdrop on any screen; it had been broken since an earlier edit days before.*

## What happened

`phone-game.css` held a line left over from a textarea rule that had moved to another file:

```css
.pop-menu .danger { color: var(--red); }
  color: var(--fg); font: 300 17px/1.55 var(--font); resize: none; outline: none; }
.viewer { position: absolute; inset: 0; z-index: 88; background: rgba(4, 3, 6, 0.97); ... }
```

CSS error recovery treats everything from `color:` up to the next `{` as a selector, which is invalid, so the parser skips that "rule" including `.viewer`'s block. `.viewer.show` (a separate rule further down) still applied, so the viewer's image and buttons appeared with no backdrop, over the page behind.

## How it was found

A headless-browser check read the element's computed style while open: `position: static`, `background-color: rgba(0, 0, 0, 0)`, `z-index: auto`. None of the `.viewer` declarations had applied. A brace-depth count over the file went negative exactly at the orphan line.

## The guard

```python
# brace depth per line; a negative depth is an orphaned rule tail
d = 0
for n, line in enumerate(open(path, encoding='utf-8'), 1):
    d += line.count('{') - line.count('}')
    if d < 0: print(path, 'orphan "}" at line', n); break
```

Run it over every stylesheet a change touched (it costs nothing), and treat "this element suddenly lost its styles" as "check the rule before it in the file", not "check this rule".

Related: `css-rejected-mask-gradient-computes-to-none.md` (another silent drop), `prefix-css-classes-per-feature-short-names-collide.md`.
