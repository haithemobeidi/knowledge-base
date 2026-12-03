---
stack: [css, chromium, web, prototyping]
kind: gotcha
last_verified: 2026-12-03
---

# A clamped line (`display: -webkit-box`) turns every element child into a block: a wrapper span splits the text

**One-liner:** text clamped with the legacy `display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: N` only flows inline while its children are text and the inline pieces it was built from. Wrap a few words in a new element (a `<span>` around a name, to make it clickable) and Chromium lays that element out as a block of its own: the line breaks before and after it, and the words inside can overlap. `display: contents` on the wrapper did **not** fix it. Put the new attributes and classes on the spans that already carry the words instead, and add no wrapper.

*Playmoir's redesign mock, 2026-12-03: making names in a clamped hero headline open a Codex. Chromium (Edge headless and Chrome).*

## What it looked like

The headline "Reached Volcanic Island Camp and rested at the hot springs…" was built as one `<span class="w">` per word (for a word-by-word reveal), inside a 4-line clamp. Wrapping the three words of the place name in `<span class="ent" data-ent="loc:volcanic island camp">` gave:

- "Reached" on its own line, then "Volcanic" and "Island" drawn on top of each other, then "Camp", then the rest of the sentence.
- The clamp then counted five lines, so a fit routine that trims lines to fit the space cut the headline down to one.

`display: contents` on the wrapper still broke the line the same way in a clamped box.

## The fix

No wrapper. Every word of the name carries the same key, so any word opens it:

```js
const ent = tag ? ` cx-n" data-ent="${tag}:${name.toLowerCase()}` : '';
out += `<span class="w${cls}${ent}" style="--i:${i++}">${word}</span>`;
```

Style each word (`.w.cx-n { text-decoration: underline … }`); the click handler uses `closest('.cx-n')`.

## Also on the way

The first class name tried, `.ent`, was already the game page's entry row (`display: grid; padding-bottom: 30px`), which made every name word a 30px-tall grid. Same family as [prefix-css-classes-per-feature-short-names-collide.md](./prefix-css-classes-per-feature-short-names-collide.md): one bug hid behind the other, and both looked like "the headline is broken".

## Checks

- After touching text inside a clamped element, measure its line count (`offsetHeight / line-height`) at more than one width; a split line still renders, just wrong.
- If you need a hover box around a phrase in clamped text, draw it on each word, not on a wrapper.
