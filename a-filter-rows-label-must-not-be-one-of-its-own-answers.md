---
stack: [ux, copy, filters, design]
kind: gotcha
last_verified: 2026-12-14
---

# A filter row's label must not be one of its own answers, and a yes/no filter is a pill, not a category

**One-liner:** "On this machine: All / Installed / Not installed" reads as "on this machine means installed", and "Pick back up: All games / Games you've drifted from" dresses a single on/off filter as a category; make what is a filter in itself an on/off pill named for what it shows, under one "Show only" row, and keep labelled rows for real categories.

## Where it was found

Playmoir's Library filter sheet, 2026-12-14. Both rows had been in the old app for months and in the approved mock; the product owner's first read of the built sheet was: "filter doesn't make sense ... On this machine means installed, so the filter name should be different, and Pick Back up is it's own filter not the category." Three shapes went into the mock as an A/B/C toggle (the pills; a renamed row with Either / Yes / No plus a switch; as built) and the pills were picked in one word.

## The rules that came out of it

- **A row label names a dimension; its pills name values on it.** If the label could itself be a pill ("On this machine", "Installed", "Favourites"), it is a value, and the row is really a yes/no.
- **A yes/no filter gets one control.** An "All / Only X" pair is two pills doing a checkbox's job, and it makes the user read "All" three times in one sheet.
- **Group the yes/no filters in one row, "Show only", as on/off pills**, each named for what turning it on shows ("On this PC", "Not installed", "Pick back up"). A second click turns a pill off. Two pills that cannot both be true may share one choice (one on turns the other off) without becoming a labelled row.
- **Labelled rows are for dimensions with several real values**: where it came from (All / Steam / Other), sort order.
- **A pill's count must equal what turning it on shows.** "On this PC (67)" that shows 74 covers (because seven items with no install state pass the filter) is the next thing a careful reader trips on; decide whether such items belong under neither pill before shipping the number.
- Use the same words as the object it filters: the pill says "On this PC" because the cover's tag does.

## Why the mock did not catch it

The sheet was approved in a mock where the eye was on the screen around it, and the two rows were inherited wording nobody had re-read. A filter sheet is read word by word only when it is used on real data. Put the sheet's wording in front of the owner as its own question, and when it is questioned, show alternatives as clickable variants, not as a description.
