---
stack: [sync, sql, local-first, powersync, sqlite]
kind: gotcha
last_verified: 2026-12-16
---

# A sync-down read that joins children to their parent loses the orphans without a word

**One-liner:** `SELECT … FROM entries JOIN games …` looks like a harmless way to fetch an entry with its game's key. On the way down from the cloud it also means: an entry whose game has no cloud row does not exist. It is in the cloud, it never arrives, and nothing is logged.

## How it showed

Playmoir's desktop app (2026-12-16). A cleared PC refilled from the cloud with 287 of 288 entries, the same two runs in a row. The missing one belonged to a game whose own cloud row was gone. The entry had synced up perfectly and could never come back down. The same join sat in the reads for tips, recaps and names.

An inner join is a filter. In a report that is a choice. In a sync path it decides which of the user's rows survive a new device.

## Do

- **Read the children alone.** Carry the parent's natural key on the child row, or look the parent up locally afterwards.
- **Skip on a missing LOCAL parent, and count the skip.** "1 entry is waiting for its game" in the log would have found this at once.
- **Run the child pass again when parents land**, because arrival order is not promised. The test: put the child first and the parent second, and check the child appears.
- **Fix the source too.** A parent deleted without its children is its own bug on the server. The client must still not hide the result.

## Find the others

Grep the sync layer for `JOIN` in anything that reads the replica. For each one, ask what happens to the left row when the right one is missing. Then run the cleared-device test and compare ids, not only counts ([test-a-wipe-and-restore-by-comparing-every-column.md](./test-a-wipe-and-restore-by-comparing-every-column.md)).

## Related

- [tombstone-vs-hide-for-mirrored-data.md](./tombstone-vs-hide-for-mirrored-data.md)
- [silent-refusals-make-clean-logs-meaningless.md](./silent-refusals-make-clean-logs-meaningless.md)
