---
stack: [data, migrations, dashboards, process]
kind: gotcha
last_verified: 2026-12-12
---

# An import that stamps every row's "updated" time with the day it ran makes every item look new

**One-liner:** a migration that writes `updated_at = today` on each row it imports erases the one signal a board sorts and ages by: after the move, every item reads "changed today" and "most recent first" means nothing. When you import, carry the source's own date (its last dated note, or its creation date when it has none). When you show data that was already imported that way, age and sort by the creation date and treat "updated" as real only when it differs from the import day.

*The cross-project board, 2026-12-12. Checkpoint's 116 ledger items moved into the harness Vault that morning; the first board showed "now" on every card. The move's parser had set `updated_at` to the run date for each row while keeping the ledger's real creation date.*

## Why it is easy to miss

The import is checked for what it must not lose (every item, every word), and those checks pass. A timestamp it *adds* is never compared with anything, and nothing reads it until a view sorts by it, often weeks later, after the source is archived.

## What to do

- **In the importer:** `updated_at` comes from the source (the newest dated line in the item, else its creation date), never from the clock. Only a real later edit moves it.
- **In a view over data already imported:** show the age since creation; say "last changed" only when it differs from creation. Sorting newest-first by creation date is honest; by `updated_at` it is a coin toss.
- **Test the importer with a view in mind:** after a rehearsal, group the imported rows by `updated_at`. One bucket holding everything is the bug.

## Related

- [ai-seeded-demo-data-lies-on-camera.md](./ai-seeded-demo-data-lies-on-camera.md): another way data that passed every check still shows the wrong thing.
