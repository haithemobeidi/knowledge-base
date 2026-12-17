---
stack: [backup, restore, sync, testing, sqlite]
kind: technique
last_verified: 2026-12-16
---

# Test a wipe and restore by comparing every column with a snapshot, never by counting rows

**One-liner:** "288 of 288 entries restored" was true while 237 of them had lost a field. Row counts prove that rows came back, not that they came back whole. Snapshot the database, the files and the links between them, run each destructive path for real, then diff every column of every row.

## What the counts hid

Playmoir's desktop app, export, wipe and restore on a real account (2026-12-16). Every total matched. The diff showed:

- 237 entries without their AI summary (not in the export's column list)
- 35 game statuses and 5 reminders gone (kept on the parent row, which the restore matched but did not update)
- hand-added games missing, and every trophy detached from the entry it was on

Only a line elsewhere in the app ("239 sessions have no summary") gave it away.

## The method

1. **Snapshot outside the app's reach**: a copy of the database file, the media folder's file list with sizes, and the link tables. Say where it is and when it will be deleted.
2. **Run the real paths**, each from the same start: clear this device and refill from the cloud; wipe the cloud and refill from this device; wipe both and restore from the file.
3. **Diff by natural key, column by column.** Local ids change, so match on something stable (a sync id, or game plus time). List the columns expected to differ (ids, upload stamps) and investigate every other difference.
4. **Check what the server accepted**, not only what was sent. Restored statuses were refused as older than the cloud's copy, and only a second read showed it.
5. **Run it again after the fix.** The second full run found what the first had masked.

## Say what came in, not what the file held

An import that reports the file's totals lies in the most common case: "Imported 288 entries" for a backup whose every row was already there. Check identity before inserting and count three things: added, already here, left out and why (deleted here on purpose, or would not go in). Catching a UNIQUE failure per row to detect duplicates hides the real failures among them.

## Related

- [detect-a-remote-wipe-before-reconnecting.md](./detect-a-remote-wipe-before-reconnecting.md)
- [shared-schema-multiple-projections-drift.md](./shared-schema-multiple-projections-drift.md): why an export's column list falls behind the table.
- [negative-control-before-trusting-a-probe.md](./negative-control-before-trusting-a-probe.md)
