---
stack: [sync, local-first, sqlite, powersync]
kind: gotcha
last_verified: 2026-12-12
---

# A mirror pass must shield every row the user changed since the pass began

**One-liner:** when an app copies a sync engine's database into its own (a "write-through mirror"), the guard that stops a stale cloud value overwriting a fresh local edit has to be judged per row as the union of *guarded when the pass began*, *guarded when this row is written*, and *changed at any moment since the pass began*; a once-per-pass snapshot loses a click made mid-pass, and a per-row "is it guarded now" loses a change whose guard came down before a slow pass reached it.

## Where it was found

Playmoir's Windows app keeps its own SQLite (read by the UI and by Rust) and PowerSync's web database (synced with the cloud), joined by a mirror that walks the whole library per pass (~2 to 4 s for ~400 games). A status write is local first, uploaded 3 s later, and guarded ("don't touch") until the upload lands in PowerSync's copy. Verified 2026-12-12 with a tester driving the app over CDP:

1. **Guard read once per pass:** Paused, 6 s, In progress: the PC showed Paused for ~30 s while the cloud said In progress, in most runs. The pass had read the guard before the click.
2. **Guard read per row, "now" only, plus "at the start":** 6/6 on the reproduction, but 1 of 10 in a sweep failed: a pass that began just before the click took ~3.8 s to reach the game, by which time the click's 3 s guard was already down, and it wrote the older value.
3. **The union with "changed since the pass began":** each guard mark takes a token from one counter, kept after release; the pass records the counter when it begins and shields any row marked after it. 39 of 39 runs passed, including a 33-run sweep around the failing timing.

The same hole, unguarded, hit reminders: a swap at the cap nulled the new reminder 0.6 to 2.4 s after the click and restored it ~25 s later (3 of 5 runs); the same guard on the reminder pair took it to 8 of 8.

## The mechanism

A pass holds rows read when it began. Any local edit made after that moment is newer than the pass's copy of that row, whether or not its guard is still up when the pass gets there. So the question per row is not "is this row guarded?" but "has this row been edited since my snapshot?". The guard-while-pending half still matters for edits made just before the snapshot whose upload had not landed yet.

## Do

- Raise the guard **before** the local write and release it after the sync engine's copy is written, in one helper every write goes through (status, reminders, anything user-set).
- Give each mark a token from one monotonic counter; keep each row's newest token after release; let a pass ask "marked since token T?".
- Do not let a correction wait behind a long dependent cascade; if a stale write still happens, the heal should be the next pass, not the next quiet moment.

## How we found these at all: a two-device baseline

Every earlier audit read the code file by file and checked the happy path ("does a change reach the other device"), which worked. Before fixing anything, run a scripted baseline across two real devices with: precise timing sweeps, a device truly offline while it edits, and a free (non-syncing) account. It found four bugs in one sitting that no audit had: the mirror race above, a free account's launch download wiping its own edits, an older offline edit beating a newer one at the server (last arrival wins), and a phone that stopped live-following after a relaunch.

## Related

- [[local-fixture-reverts-under-authoritative-sync]], [[single-writer-field-still-needs-a-monotonic-guard]], [[coalesced-sync-pass-starves-a-second-queue]].
- PowerSync's own design avoids the whole class with one store: "While mutations are present in the upload queue, the client does not advance to a new checkpoint" (docs.powersync.com/architecture/consistency). A two-store mirror re-implements that guarantee by hand.
