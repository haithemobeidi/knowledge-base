---
stack: [react, react-markdown, markdown, css]
kind: gotcha
last_verified: 2026-12-20
---

# Showing a reply's single line breaks: `white-space: pre-wrap` on paragraphs and list items puts blank lines in lists

**One-liner:** markdown folds a single line break into a space, so a model's "1\n2\n3" renders as "1 2 3". `white-space: pre-wrap` on `p` and `li` shows the breaks, but react-markdown's tree keeps newline text between a list item's blocks, so loose and nested lists gain blank lines (measured: twice as tall). Add hard breaks to the markdown text instead, or turn soft breaks into break nodes in a small plugin of your own.

*LLM Hub, 2026-12-20 (react-markdown with remark-gfm, React 19). Two local models fixed the same bug two ways; both rendered through the real renderer and laid out in headless Chrome on ten reply shapes, line counts compared against the unfixed version.*

## Why pre-wrap fails

The rendered tree for a loose list item is `li` → `"\n"`, `p`, `"\n"`, `p`, `"\n"`, and a nested list is `li` → `"top"`, `"\n"`, `ul`, `"\n"`. Normal white-space collapses those newline texts to nothing; `pre-wrap` on the `li` makes each one a line. A loose item ("1. **First**", blank line, indented text) showed its number alone on a line with gaps below it, and nested lists got a blank line around every inner item. Tight lists, tables, code and plain paragraphs looked fine, which is why a test on the reported case alone passes.

## The fix that held

Before rendering, give each line that is followed by another non-empty line a hard break (two trailing spaces), except inside fenced code (track ``` and ~~~ opening and closing lines) and on table rows (lines starting with `|`). Measured: identical to the unfixed render everywhere except the lines meant to break. A GFM table without edge pipes still parsed, and a Windows path ending in `\` now keeps its backslash (at a line's end it was read as a hard-break marker and vanished).

## The same pass keeps a Windows path's backslashes (2026-12-20)

Markdown reads a backslash before ASCII punctuation as an escape and drops it, so a model writing `C:\Users\me\Documents\_notes\x.txt` in prose shows `Documents_notes`, and `C:\repo\.git\hooks` shows `repo.git`. In the same pre-render pass, outside fences and outside inline code spans, find drive-letter paths (`(?<![\w`])[A-Za-z]:\\[^\s`<>|"*]*`) and double each backslash in them that is followed by punctuation; leave an already doubled one alone (a model that writes `C:\\Users` meant one). Checked through react-markdown on eight shapes: a path in prose, a `.git` path, a bolded path, a path in a code span and in a fence (both untouched), an already doubled path, plain escapes like `\*` (still escapes), and line breaks.

Cleaner by construction, if you can add a few lines: a remark plugin of your own that splits each text node at `\n` into text and `break` nodes; code is a separate node type, so fences need no tracking. (`remark-breaks` is that as a package.)

## Also

Render the user's own messages as plain text with `white-space: pre-wrap`, not as markdown: markdown spent the backslash in a typed `Vibe Projects\_x`.

Check list shapes (tight, loose, nested), quotes, tables and code in a real browser, not only the case that was reported.

## Related
- [[compare-local-agent-models-with-the-tasks-lessons-held-out]]: how the two fixes were produced and compared.
