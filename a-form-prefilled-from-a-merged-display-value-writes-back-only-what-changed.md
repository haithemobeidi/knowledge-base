---
stack: [forms, data-modelling, react]
kind: gotcha
last_verified: 2026-12-13
---

# A form prefilled from a merged display value must write back only what changed

**One-liner:** when a field shows one value made from two columns ("the more specific place, else the region"; "the plan, else its older mirror"), saving the form untouched writes that merged value into ONE column and clears or overwrites the other: opening and saving, with no edit, destroys data.

*Playmoir desktop, 2026-12-13: a panel that turns a note into a session, with a "Where" field.* The row shows `sub_location || region`, so the panel prefilled "Where" with that, and its save wrote `region = <field>` and cleared `sub_location` (so the words just typed would not sit hidden under the old ones). For an entry holding both ("Area" and "Zone"), pressing Save without touching anything gave `region = "Zone"` and no sub-location: "Area" was gone. Found by an independent code review, not by the click-through test, whose test data never had both columns filled. Confirmed fixed in the running app with a seeded entry holding both.

## The mechanism

A display rule that merges columns is lossy by design, which is fine for reading. A form that round-trips through it applies the loss as a write. The same shape appears wherever an edit surface is built from "what the row shows" instead of "what the row stores": a full name split back into first and last, a formatted date parsed back, a `COALESCE` shown as one input.

## Do

- Keep one helper that says what the form shows for a record, use it for the prefill AND as the baseline the save compares against, and write a column only when the field's value differs from that baseline and is not empty.
- Decide what "cleared" means separately (here: an emptied field writes nothing; clearing is the row's own edit mode).
- Give the test a record that fills every column the display rule merges. A fixture with one of the two columns empty cannot show this bug.
