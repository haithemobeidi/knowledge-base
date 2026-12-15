---
stack: [sync, local-first, sqlite, powersync]
kind: gotcha
last_verified: 2026-12-15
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
- Treat every clause that lets a copy win regardless of age (a tombstone, a "differs" check) as a field, and guard it.
- When a guard makes a pass skip a row, make the guard's release start one more pass. Do not count on the watch: it only fires for the tables it reads, and a guard can outlast the row's own write.

## A third field, and two things the first fixes did not teach (2026-12-13)

The day after status and reminders were guarded, a tester deleted a journal entry straight after typing in it, and the entry came back by itself, on screen under its own "Entry deleted" toast, for about 30 s.

**A "wins whatever its age" clause is an unguarded field.** The entries mirror wrote a row when the cloud copy was newer **or its `deleted_at` differed**; the second half was there on purpose (a tombstone from another device may not move `updated_at`), and it is exactly the hole a stale pass walks through. Measured through the app's own save and delete functions, 500 ms apart: local `deleted_at` set at the delete, NULL again ~450 ms later carrying the *edit's* `updated_at`, the sync engine's copy still tombstoned, healed ~30 s later behind the cascade. 3 of 3 before; with the tombstone guarded like any other user-set field (raised before a delete's or a restore's local write, released when the engine's copy holds it), 14 of 14 deletes held and 6 of 6 undos stayed undone, two of the runs inside one clock second. Undo has the same hole in the other direction: a pass holding the tombstone re-deletes what you just restored.

**Do not reach for a timestamp rule instead.** "Apply a differing tombstone only when the copy is not older than the local row" is one line and looks right. Reasoned, not run: with second-granularity stamps an edit and a delete inside one second tie, and with any clock skew a delete made on a slow-clocked phone is "older" than the desktop's edit of seconds before and would never land. The guard only ever shields rows this device just changed, for as long as its own write is in flight.

**A skip must be followed by a look.** This one came from an independent code review, not from any test. The guard stays up until every write of the cascade has landed in the engine's copy (the entry, then its captures and memos), but the entries watch fires again only when the entries or games table changes. A pass that starts after the entry's own write and before the last child's write skips the entry, and then nothing ever fires for it again. The device's own change is safe (local already holds it); a change to that entry from another device that arrived in the window would sit unmirrored until something else touched the table. Fix: a pass that leaves a row alone *while a guard is up* asks the guard's registry for one more pass, and the registry runs it once no guard of that group is up, including when a guard expires by its failsafe. Verified: a change written to the engine's copy while a guard was held stayed out for 3 s and reached the local row 0.7 to 3.1 s after release, 3 of 3.

**Children wait with their parent.** The captures-and-memos pass skips rows whose parent entry is shielded; otherwise a stale pass re-tombstones the captures of an entry you just restored.

Testing any of this from the page has its own trap: a guard raised through a second copy of the registry module proves nothing. See [[tauri-multiwindow-dev-hmr-stranding]], the last section.

## A fourth field, found by sweeping the gap between two clicks (2026-12-14)

Status, reminders and an entry's tombstone were guarded; the game row's own `deleted_at` was not, because a delete "cascades" and the cascade's guard was written for the children. Delete a hand-added game, click Undo 1.5 s later, and 1 try in 10 the game left the list again a second after the Undo: the pass started by the delete's own echo was still walking the library with the older row and wrote the delete back; it healed about 26 s later, when the Undo's echo got its turn. The row tells the story if you poll it: `(deleted T, updated T)`, then `(NULL, T+1)`, then `(deleted T, updated T+3)`: the ORIGINAL delete stamp with a fresh `updated_at` is the mirror's signature, since a user action would stamp both anew.

**An Undo is the write most likely to race the first write's echo**, because it always follows it by a second or two, which is how long a pass takes. So: when you guard a parent's children, guard the parent's own field in the same change; and list every column the mirror writes with a plain `= excluded.x` and ask of each "can the user set this here?".

**How to find the next one:** have a tester do the two actions a fixed gap apart, sweep the gap (0.3 to 3.5 s), and poll the row every 150 ms from the first click, printing only its changes with their times. One clean run proves nothing for a 1-in-10 race: 30 tries at the failing gap after the fix, and the failing sequence printed before it, is the proof. Then check the guard has not made the row deaf: write the change to the engine's copy only (as another device would) and watch it land in the local row.

The same sweep measured a cost nobody had named: a SECOND change from another device, arriving within half a minute of one the mirror applied, waited 20 to 30 s, because the pass that applied the first one runs its whole follow-up cascade (the child tables) before it looks for pending work again. Right final value every time; it is why every race in this family healed "about half a minute later".

## A child removed on its own is a fifth field (2026-12-15)

The captures pass skips the rows of a shielded ENTRY, so captures were safe whenever an entry was deleted or restored. Removing one capture from an entry that stays raised no guard at all: the delete passed an empty set of marks. The user's words: the picture "flashes back for a second when you click undo, then disappears and then comes back". Undo pressed 0.7 s after the removal: live at 20 ms, deleted again at 598, live at 1344, and the screen followed each a quarter of a second later. Pressed 3 s after, it was clean, which is why nobody had reported it.

**Fix:** the child's own delete and restore raise its parent's guard, since the parent is what the child's pass asks about. Clean at 300, 700 and 1200 ms afterwards.

**When you guard a family, list every write that touches a member, not every member.** "Entries, their captures and their memos are covered" was true for the cascade and false for the single row.

**To see a flicker, put the screen and the row on one clock.** A `requestAnimationFrame` loop in the page that logs a value only when it changes, beside a script polling the row every 8 ms, both stamped with `Date.now()`, sorted together. Six lines say which side moved first; a screenshot or a "cannot reproduce" says nothing.

## How we found these at all: a two-device baseline

Every earlier audit read the code file by file and checked the happy path ("does a change reach the other device"), which worked. Before fixing anything, run a scripted baseline across two real devices with: precise timing sweeps, a device truly offline while it edits, and a free (non-syncing) account. It found four bugs in one sitting that no audit had: the mirror race above, a free account's launch download wiping its own edits, an older offline edit beating a newer one at the server (last arrival wins), and a phone that stopped live-following after a relaunch.

## Related

- The guard lives in memory, so it ends when the app does: [[write-a-change-down-before-you-make-it]].
- [[local-fixture-reverts-under-authoritative-sync]], [[single-writer-field-still-needs-a-monotonic-guard]], [[coalesced-sync-pass-starves-a-second-queue]].
- PowerSync's own design avoids the whole class with one store: "While mutations are present in the upload queue, the client does not advance to a new checkpoint" (docs.powersync.com/architecture/consistency). A two-store mirror re-implements that guarantee by hand.
