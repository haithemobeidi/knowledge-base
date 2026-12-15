---
stack: [sync, local-first, sqlite, powersync, tauri]
kind: pattern
last_verified: 2026-12-15
---

# Write a change down before you make it, or closing the app undoes it

**One-liner:** if an app saves locally first and hands the change to its sync engine afterwards, what says "the local value is newer" must be on disk, not in memory. Otherwise quitting in between makes the next launch copy the older value back over the edit.

## Where it was found

Playmoir's Windows app (local SQLite for the screens, PowerSync's own database for the cloud, a mirror between them), 2026-12-15. In-memory guards stopped the mirror from overwriting a fresh edit ([[a-mirror-pass-must-shield-what-changed-since-it-began]]). A page reload right after the click, standing in for a quit: a status, whose send waits out a 3 s debounce, was lost 9 of 9 times; a delete 3 of 3. And a NEW row whose send was lost stayed on that PC for good, because nothing ever looked for it.

A `pagehide` flush did not save it: the status already had one, and it lost 9 of 9.

## The pattern

A small local table, one row per field: `(table, row_id, column, value, made_at, token)`.

1. Write the change down. 2. Make the local write. 3. Send it to the engine's store. 4. Strike it off, by token, only once that store **holds the row**.

At launch, send what is left **before any mirror pass starts**. After the fix: 15 of 15 statuses and 5 of 5 deletes kept.

## What bit us building it

- **"The send resolved" is not "it arrived".** On a device still doing its first sync, or signed out, an UPDATE matches no row and succeeds. Ask with a SELECT first: PowerSync's views report 0 rows changed whether or not one matched. Keep the line, and send it as the row arrives, before the pass that would write the row's older value.
- **A late change must lose to a newer one.** Every send carries when the user made it, and the server keeps the newest per field. **All senders of a column carry the time or none do:** an untimed send is stamped on arrival, so an earlier untimed click beats a later timed one. That includes INSERTs, or a create beats the edit made after it.
- **One clock offset, never one per upload.** Correcting each upload by its own "sent at" also measures how slow that upload was, so a slow delete and a quick Undo swap places. Read the server's time once, before the first upload, and add the same offset to everything. The PC here was 1.2 s slow.
- **Server routes that write the same column stamp it too.** A "restore" endpoint that set `deleted_at = NULL` without a stamp would lose to an old delete arriving later.
- **A late change must not move `updated_at` backwards**, or a client that compares it never takes the newer edit it already missed.
- **The second caller waits too.** Two mirror passes start together at first sync; the one that does not start the send must still wait for it.

## How much of this to build

The two ordinary cases (a change, then a quit; a new row, then a quit) are the reason. The rest is what makes the fix itself safe. We also chased pre-2025 dates, a second account and a quit 50 ms after the click, at about a million tokens of test agents; none of those was worth it for an app with a hundred users.

## Related

- [[a-mirror-pass-must-shield-what-changed-since-it-began]], [[local-first-sync-with-d1]] (Patterns 1 and 14), [[single-writer-field-still-needs-a-monotonic-guard]], [[tauri-multiwindow-dev-hmr-stranding]] (testing any of it).
