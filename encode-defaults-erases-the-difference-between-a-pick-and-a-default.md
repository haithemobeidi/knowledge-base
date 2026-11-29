---
stack: [kotlin, android, kotlinx-serialization, settings, migration]
kind: gotcha
last_verified: 2026-11-20
---

# With `encodeDefaults = true`, a stored default looks like a user's choice: changing a default needs a one-time migration flag

**One-liner:** kotlinx.serialization with `encodeDefaults = true` writes every default value to disk, so a stored value can no longer tell "the user picked this" from "this was the default when it was written". To change a default, add a one-time migration flag field and apply the move at the store's single read door. It is idempotent: the next write records the flag.

*Playmoir Android (track `android`), 2026-11-20. `SettingsStore` carries the flag (first `accentAmberMoved`, later `accentTwilightMoved`) and `JsonStore` an `upgrade` hook (2026-11-19). The founder accepted that real violet pickers moved too, because they cannot be told apart.*

## The trap

Normally a changed default only affects users who never set the field, because their file does not contain it. With defaults encoded, every file written by an older build contains the old default as an explicit value. Changing the default in code then changes nothing for existing users, and a blunt "rewrite the old default to the new one" would also overwrite people who really chose it.

## The pattern

1. Add a field such as `accentTwilightMoved: Boolean = false`.
2. At the **single place the store is read**, if the flag is false and the stored value is one of the old defaults, replace it with the new default and treat the flag as true.
3. The next write persists the flag, so the move happens once. A user who picks the old value again afterwards keeps it.
4. Keep it idempotent, and make sure old files still decode: a superseded flag left in old files must be ignored by the decoder, not crash it.

## The honest limit

Users who chose the old default on purpose cannot be told from users who never chose, so they move too. Decide that on purpose and record it, as the founder did here.

## Related

- [strict-schema-at-a-sync-boundary.md](./strict-schema-at-a-sync-boundary.md): decoding stored data across versions.
