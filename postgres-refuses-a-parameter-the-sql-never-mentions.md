---
stack: [postgres, node-postgres, sql, powersync, sync, conflict-resolution]
kind: gotcha
last_verified: 2026-12-12
---

# Postgres refuses a statement sent a parameter its SQL never mentions: give a placeholder its number where you write it

**One-liner:** A SQL builder that collects its values up front and then assembles the text from conditional pieces will, for some input, send a value whose `$n` appears nowhere in the statement. Postgres rejects that statement before it runs ("could not determine data type of parameter $1"), whatever the data. Number a parameter at the moment its placeholder is written into the text, and assert in a unit test that the SQL mentions exactly `$1..$n` for the `n` values sent, across every shape the input can take.

## Where it was found, and how it was verified

Playmoir, 2026-12-12. A server-side "newest change wins, per field" rule for a PowerSync upload endpoint (Node, `pg`, Supabase Postgres through its transaction pooler) went live and every upload failed for about six minutes with `could not determine data type of parameter $1`, until the previous image was redeployed. Reproduced afterwards through the real apply function inside rolled-back transactions: of 226 uploads covering every writable column of eight tables, the only ones that failed were those carrying nothing but the row's `updated_at`. After the fix the same sweep, 452 uploads with and without an edit time, passed locally and on the live machine, and a real client's marker-only upload was applied live.

## The mechanism

The builder did this:

```js
const p = params();                       // collects values, hands back $1, $2, ...
const t = `${p.add(editedAt)}::timestamptz`;   // the edit time is always $1
const value = new Map(cols.map((c) => [c, p.add(row[c])]));
// ...then, per CLOCKED column: `col = CASE WHEN stored > ${t} THEN col ELSE ${value} END`
```

Every place the edit time is used casts it, so Postgres can type `$1` whenever it appears. But it only appears inside the per-column pieces, and a change with no clocked column has none of them:

```sql
UPDATE games SET updated_at = $2::timestamptz WHERE id = $3 AND user_id = $4
-- (in essence) four values sent; $1 is never mentioned
```

Postgres infers each parameter's type from where the SQL uses it. A parameter the SQL does not use has no type, and the statement is refused when it is prepared. Nothing about the values matters, so the failure is total for that shape, and in an endpoint that applies a batch in one transaction it fails the whole batch, which the client then retries forever.

The same class of bug, one step over: a value the builder skips for another reason (here, a null `updated_at` that is deliberately left out of the SET list) still had a number reserved for it.

## The shape nobody tested: PowerSync's marker-only PATCH

The hand-written scenarios all changed a real field (a status), and all passed. The failing shape came from how PowerSync records a local write: **a PATCH carries only the columns whose values changed.** A client that writes again a value the server's copy already has (a status clicked there and back inside a debounce window, an upkeep pass that rewrites rows unchanged) therefore uploads a PATCH holding only its `updated_at` marker. That is ordinary, constant traffic, not an edge case. Confirmed live: after a there-and-back click the server row's `updated_at` moved and the status's own stamp did not.

Any server apply that assumes "an op has at least one real column" will meet this. Put the marker-only op, the empty op and the owner-only op in the test list by name.

## The fix

Number a parameter when its placeholder is written, not when its value is known:

```js
function params() {
  const vals = [];
  const add = (v) => (vals.push(v), `$${vals.length}`);
  // A value the statement may leave out: it takes its $n the first time it is
  // written into the SQL, so an unused one is never sent.
  const late = (v, cast = '') => {
    let ref = null;
    return () => `${(ref ??= add(v))}${cast}`;
  };
  return { vals, add, late };
}
```

Callers hold `t()` and `value.get(col)()` as functions and call them only inside the template that goes into the final text. A builder with nothing left to write returns `null` and the caller skips the query (an empty `SET` list is the next failure in line).

The guard that makes the whole class impossible to ship, with no database:

```js
const mentioned = (sql) => [...new Set([...sql.matchAll(/\$(\d+)/g)].map((m) => +m[1]))].sort((a, b) => a - b);
for (const row of SHAPES)            // marker only, null marker, one column, owner only, empty, ...
  assert.deepEqual(mentioned(build(row).sql), upTo(build(row).vals.length));
```

Run it through the real entry point as well, with a stub client that records the statement, so the wiring around the builder is covered ([[deploy-landed-without-its-migration-looked-healthy]] has the rest of that rule). A parameter that IS mentioned but cannot be typed from its context is a different failure and only a real Postgres shows it.

## Three more traps in the same code, from the review before the redeploy

- **One clock.** The rule compared a stored "last changed" time against "now" for uploads that carry no device time, and "now" was `Date.now()` on whichever of two server machines took the request. A later arrival handled by the machine whose clock runs behind is judged older and silently dropped, with a 200. Use the database's clock for every "now" (`statement_timestamp()`), and cap a device's future time against it in the SQL (`LEAST($1::timestamptz, statement_timestamp())`), not in application code.
- **"Behaves exactly as before" has to be true by construction.** The rollout plan said clients that send no edit time are unaffected. Judging them against "now" made that almost true. Not judging them at all (write the change whole, as the old code did, and only stamp it) makes it exactly true, and makes the statement for today's traffic the old statement plus one `SET`.
- **A coercion at a boundary that fails a batch must never throw.** The edit time is parsed by hand because a rejecting schema would wedge the client's queue; then it must be total. `new Date(ms).toISOString()` throws `RangeError` outside Date's range, and Postgres refuses year 0 and five-digit years as text. Treat anything outside a sane window (before the app existed, past year 9999) as "not sent".

Related: [[a-mirror-pass-must-shield-what-changed-since-it-began]] (the client half of the same sync audit), [[powersync-steam-backend-architecture]].
