---
stack: [any, postgres, migrations, deploy, fly-io]
kind: gotcha
last_verified: 2026-12-12
---

# A deploy can land without its migration and look healthy, because the code's own graceful-degrade guard hides the missing table

**One-liner:** If deploying the code and running the migration are separate steps, the code can go live without the migration. A guard written so deploy order can't cause errors ("if the table isn't there yet, skip the feature") will then cover the gap: the app stays up, health checks pass, and the only sign is one warning in a log. Verify a migration by reading the migration ledger table (after a dry run), never from the deploy's success or the app's health. A guard that degrades gracefully must also be loud about what it's skipping.

## The shape

Playmoir's server is a Node app on Fly with Postgres migrations run by hand (`node migrate.js --dry-run`, then `npm run migrate`). A deploy does not run them. Release v168 added a global art table (migration 0033) and code that fills it from Steam in the background.

The code was written to survive either deploy order. A check (`artTableReady()`) asked whether the table existed; if not, the background fill was skipped, the library route served its rows without the new data, and one `console.warn` line was printed. That was the right call for availability. A missing table never caused a 500.

v168 was reported deployed with its migrate. The app was up, the library loaded, and nothing looked broken. Reading `public._migrations` showed it stopped at 0032. Migration 0033 had never run, so the feature the release existed for was doing nothing, and only one log line out of thousands said so. Running the dry run and then the migrate created the table. The fill was then verified by counting rows (408 of 408 games).

## Why it hides

- A graceful-degrade guard is built to make "the dependency isn't there" look like normal operation. That is its job, and it does the same job when the dependency is missing by mistake.
- Health checks test that the process answers, not that the release's feature runs.
- A two-step deploy reports each step on its own. The visible step (code live, new version number) feels like the whole deploy.

## The rule

1. After any deploy that carries a migration, read the migration ledger table and confirm the newest migration's name is there. Run the dry run first: it lists what is pending, so "nothing pending" after the real run is itself the check.
2. Then confirm the feature did its first unit of work (here: rows appeared in the new table), not just that the app is healthy.
3. Make the guard loud. Log it at warning or error level with the migration's name ("table X missing, migration 0033 not run, art fill disabled"), and better still expose it on a status route or startup check that a post-deploy probe can read. "Skipped quietly" is fine for a few seconds of deploy order, not for a whole release.
4. If the platform allows it, run migrations as part of the release (a release command that fails the deploy when the migration fails), so the two steps can't come apart.

## Related

- [[sql-migration-runner-auto-baseline]]: the runner this project uses (dry run, per-migration transactions).
- [[silent-refusals-make-clean-logs-meaningless]]: the same family, a failure designed to be invisible.
- [[negative-control-before-trusting-a-probe]]: a post-deploy probe that can't come back red tells you nothing.

## Verify through the real entry point, and smoke-test one real request right after the deploy

Found 2026-12-12: a per-field conflict rule for the upload endpoint passed 10 scenarios against real Postgres in a rolled-back transaction, but the script called the SQL builders directly. Deployed, every upload failed with "could not determine data type of parameter $1" (the production path, `applyOp` via `/upload`, built a statement the test never had); clients queued their writes and nothing was lost, and redeploying the previous image (`flyctl deploy --image <previous>`) restored uploads in ~6 minutes. Rules: verify a server change through the same entry point production uses, with a real payload captured from a client; note the previous image before deploying; immediately after the deploy, push one real write and watch it land (the client's queue draining plus the server log), before calling it done.

What the second attempt added, the same day. **One captured payload is not the proof either.** Replayed through the real entry point, an ordinary status change passed; the shape that had failed live was a change carrying nothing but its `updated_at` marker, which no hand-written scenario had (the cause is [[postgres-refuses-a-parameter-the-sql-never-mentions]]). So the proof became mechanical: inside rolled-back transactions, on temporary copies of every table filled from one real row each, send every writable column alone, with the marker, the marker alone, an empty change, full-row writes, a delete and a re-insert, each with and without the optional fields (452 uploads). Three habits worth keeping from it:

- **The proof takes the module under test as an argument**, so the identical script runs against the working copy, against the version that failed (it must fail there: 18 ways, all one shape, which is what shows the sweep can see the bug) and against today's live code (a baseline: four refusals of a deliberately incomplete row turned out to be old behaviour, not a regression).
- **Run it on the deployed image right after the deploy** (piped over the platform's SSH, pointed at the image's own module), then make a real client do the failing shape and read the row afterwards. That is three independent looks: the code in the image, the path a client takes, and what landed.
- **A partial run must not print a pass.** The script's quick mode covered six columns of one table; its last line and exit code now say what was skipped, because the code comment names this script as the deploy gate.
