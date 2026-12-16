---
stack: [data-model, sync, journaling, forms]
kind: gotcha
last_verified: 2026-12-16
---

# Letting someone date a record in the past: split when it happened from when it was written

**One-liner:** the day you let a person file something under an earlier date, "created" stops meaning one thing. Put the past date on the field that orders and groups the record, keep the "last changed" stamp at now, and go through everything the form fills in for "now", because most of it is wrong for a past day.

## Where it was found, and how it was verified

Playmoir (a game journal; Tauri 2, SQLite, PowerSync to Postgres), 2026-12-15. A new button lets you write about a day weeks ago, and the entry lands on that day. The shared create function already had an optional `at`, used until then only by the test-data seeder, and it set `created_at` **and** `updated_at` to the same past instant. Found by reading every consumer of the two columns before the first real use. Then run in the app: an entry dated two months back keeps its date after a sync, and one dated March 2024 makes the "a session changed since this was written" notice appear.

## What goes wrong with one date

- **"Has anything changed since?" goes blind.** A summary, an export or a cache that compares its own time with `MAX(updated_at)` sees a row last touched two years ago and says it is up to date. The new record is missing from it and nothing says so.
- **Newest-change-wins sync reads it as an old edit.** Where conflicts are settled by when a change was made, a brand new row that claims to be two years old carries the weakest possible claim.
- **Incremental reads skip it.** Anything that asks for rows changed after a cursor never returns it.

The seeder had lived with this for months, because nobody asks whether test data is stale.

## The fix

1. `created_at` (or better, a field named for what it is: `happened_at`) takes the past date. `updated_at` is always the wall clock. Both copies of the row, local and cloud, get the same pair.
2. Pick the moment inside the day from evidence, not midnight. Here it is the time of the achievement the entry is about, so it sorts correctly among the day's other records and can never slip over a timezone edge into the day before.
3. **List what the form pre-fills or sets off for "now", and decide each one.** In this app: the plan carried over from the last session, the screenshot waiting from the last play, continuing the entry started a minute ago, and marking the game as "playing". All four were wrong for a past day. If the form can be switched back to today, the ones that are still true must come back with the switch.
4. Say the date in the form, in words, with a one-click way back to today. Some people care which day it was; others only want it written down.
5. Look at what the earliest record decides. Here a game's timeline starts at its first entry, so writing about an old day moved the start and brought later days into view. That was wanted, but it has to be known before someone meets it.

## When not to bother

If nothing compares, syncs or reads by the changed stamp, one date is fine. It stops being fine quietly, the day the first such reader is added, so the split is cheap insurance in anything that syncs.
