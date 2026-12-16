---
stack: [powersync, sync, auth, sqlite]
kind: gotcha
last_verified: 2026-12-16
---

# PowerSync's documented logout call also throws away the writes that have not uploaded yet

**One-liner:** `disconnectAndClear()` is what PowerSync's own doc comment says to call when logging out, and it empties the upload queue (`ps_crud`) along with the synced tables. A user who signs out offline, or mid-backup, loses every change still waiting to upload, silently: the next sign-in has nothing left to send. If your app keeps its own local copy, the data survives on the device but never reaches the cloud or the user's other devices.

*Playmoir desktop, 2026-12-02 (BUG-90), found by code read while adding a confirm to Sign out. Fixed and measured 2026-12-16 (below).*

## Evidence

- The SDK's comment on the method (`@powersync/common` 1.57.0, `AbstractPowerSyncDatabase.d.ts`): "Disconnect and clear the database. Use this when logging out. The database can still be queried after this is called, but the tables would be empty. To preserve data in local-only tables, set clearLocal to false."
- The JS method runs `SELECT powersync_clear(?)` in a write transaction; the SQLite core extension that implements it (`@journeyapps/wa-sqlite` 1.7.0, every `.wasm` build) carries `DELETE FROM ps_crud` next to `powersync_clear` in its strings. `ps_crud` is the upload queue. `clearLocal: false` keeps local-only tables, not the queue.
- Run, 2026-12-16: with one write waiting (`ps_crud` at 1), `disconnectAndClear()` left 0 waiting and 0 rows in every synced table; the next connect brought back the server's rows and not the write.

## Why it bites

The queue is exactly the data the server does not have yet. Clearing it is right when a *different* person is about to use the device; it is data loss when the same person signs out and back in (an expired session, a reinstall of the token, "sign out on all devices"). A free tier that deliberately keeps writes queued until an upgrade (connect only when entitled) loses its whole backlog the same way.

## The fix that was ruled

Keep the queue through sign-out and let it drain when the **same** account signs back in; clear it only when a **different** account signs in. The account check is not optional: queued rows carry the old account's ids, and an upload under someone else's session may land them in that account (check what your upload endpoint does with a row whose owner is not the caller before relying on either outcome). Use `disconnect()` at sign-out, remember which account the local replica belongs to, and call `disconnectAndClear()` at the next sign-in only if the account changed.

**As built, and what was measured.** Sign-out calls `disconnect()`. The check does not sit in the sign-in code: there are several ways in (a button, a first run, an expired session signed in as somebody else), so it sits in the one function every connect goes through, before `connect()`:

```ts
const session = await loadSession();
if (!session) return;                      // signed out: do not start a retry loop
await claimCopy(session.accountId);        // owner kept in localStorage
if (!entitled) return;                     // after the claim: a free account's backlog has an owner too
await db.connect(new Connector());

// claimCopy, one call at a time (a boot asks to connect several times over)
if (owner === accountId) return;
if (owner !== null) await db.disconnectAndClear();
localStorage.setItem(OWNER_KEY, accountId);
```

Same account back: the waiting write was still queued (1), then uploaded (0). Another account: the queue was empty before its first connect, and the write stayed in the app's own database. The warning about the upload endpoint was right here: the server stamps every row with the caller (`row.user_id = session.accountId`), so without the claim the old account's writes land in the new one. An install from before the change has no owner recorded: take its copy as it stands, since it belongs to whoever is signed in. Not run: a real sign-out and sign-in through the provider.

If the app keeps its own list of unsent changes beside PowerSync's queue, clear and keep the two together.

Cheaper stopgap: before clearing, read `getUploadQueueStats()`; online, wait for the queue to drain; offline, say in the sign-out confirm how many changes have not reached the cloud.

## Related

- [powersync-steam-backend-architecture.md](./powersync-steam-backend-architecture.md): the sync setup this sits in.
- [detect-a-remote-wipe-before-reconnecting.md](./detect-a-remote-wipe-before-reconnecting.md): the other moment a reconnect decision can lose or resurrect data.
