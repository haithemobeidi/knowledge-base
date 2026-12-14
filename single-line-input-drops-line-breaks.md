---
stack: [html, react, forms, web-platform]
kind: gotcha
last_verified: 2026-12-14
---

# A single-line `<input>` drops line breaks from its value, so saving from it joins the lines

**One-liner:** a text `<input>` cannot hold a line break: the browser strips them from any value it is given. Bind a stored multi-line text to one and the box shows the lines joined; let that box save, and the joined text is written back over the original. Never offer a one-line editor for a value another surface can write with line breaks.

*Playmoir desktop, 2026-12-14. Caught before any text was lost: a tester noticed the box holding a whole note, and the rule below was added and then checked (a two-line note: no input is drawn).*

## How it becomes reachable

It rarely starts as a bug. A small "a few words" box is built for a value that the same box creates, so it is one line by construction. Later a second surface learns to write the same field (here: a full composer, with a textarea, started saving onto the same entry), and the little box now opens on text it did not write.

## The mechanism

The HTML Standard gives each input type a value sanitization algorithm; for `type=text` (and `search`, `tel`, `url`, `email`, `password`) it is "strip newlines from the value". So `input.value = "line one\nline two"` reads back as `"line oneline two"`: joined, with no space.

In React the loss is delayed, which hides it. With `value={words}` the state still holds the original string, so a "nothing changed" comparison against the stored text passes and the Save button stays off. The first keystroke fires `onChange` with the DOM's sanitized value; the state becomes the joined text plus the keystroke; Save is now on, and writes it.

## What to do

- Decide by the VALUE, not by who made it: if the stored text contains a line break, do not draw the one-line input for it (show the text read-only, or send the user to the full editor).
- Better, take the box away once the field has been written by the larger surface: it was a shortcut for an empty field.
- A `<textarea>` keeps line breaks; a one-line look can be had with `rows="1"` if the small box must stay.
- Test with a value that has a line break in it. A walk that only types into the small box can never find this.

Related: [autofocus-scrolls-the-page-to-the-field.md](./autofocus-scrolls-the-page-to-the-field.md) (another form-field behaviour that only shows when a second surface is involved).
