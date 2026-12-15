---
stack: [react, ui, lists, forms]
kind: technique
last_verified: 2026-12-15
---

# Editing in place inside a filtered list: the edit can pull the row out from under the user

**One-liner:** when a row can be edited where it is listed, an edit can stop it matching the search or filter it was found by; pin the row being changed so it passes every filter until the user changes the filter itself, and make every "append" or "toggle" read the stored value inside the write, never the rendered one.

Found on Playmoir's Memoir page (2026-12-15) by a code review, before any user met it; each fix was then proven in the running app.

## Three ways it goes wrong

1. **The row leaves mid-edit.** Search "zebra", open the match, change the word to "lion", move to the next field. Fields save as you leave them, so the list is filtered again, the row no longer matches, and the page opens whichever row is now first. The typed text is safe and the user has lost their place. Turning a note into a session under a "Notes" filter does the same.
2. **An edit's end steals the caret from somewhere else.** "Finish the edit" blurred `document.activeElement` so that a half-typed field would save. When the edit ends because the list changed under it, the active element is the SEARCH BOX, and the user stops typing mid-word into nothing (or into single-key shortcuts).
3. **Two quick appends save over each other.** "Add to notes" appended a line to the notes as last rendered. The button came back as soon as its write landed, a moment before the list was read again, so a second press appended to the old text and dropped the first line.

## Do

- Keep an id, `keepEntry`, beside the filters. The filter function lets that id through everything except the hard scope (here, the chosen game). Set it when an edit begins. Clear it when the search, the filter or the scope changes, not when the edit ends: the row vanishing the moment you press Done is the same surprise a second later.
- Filters that act on groups (a whole day, a section) need the same exception, or the group goes and takes the row with it.
- Blur only a field that belongs to the edit: `active.closest('.the-edit-fields')`.
- Read inside the write: select the row, append, save. Hide the append action while the same text is open in a field, or it saves over what is being typed.
- Deleting the last row of a group should open its neighbour, not the top of the list. Remember the neighbour at the moment of the delete; the next read decides whether the group is really gone.
- If the delete's message carries Undo, drop any pending "Saved." first. One message at a time means the second one takes the Undo away.

## Related

- [a-debounced-autosave-hook-must-cancel-on-clear-flush-with-its-own-flag-and-compare-values.md](./a-debounced-autosave-hook-must-cancel-on-clear-flush-with-its-own-flag-and-compare-values.md)
- [a-mirror-pass-must-shield-what-changed-since-it-began.md](./a-mirror-pass-must-shield-what-changed-since-it-began.md): the same Undo, undone by a sync pass.
