---
stack: [rust, concurrency, atomics, tokio]
kind: technique
last_verified: 2026-12-20
---

# Closing a shared resource that may be in use: set the retire flag first, then read the use count

**One-liner:** to close a resource "now if idle, else when its last user lets go", with a `retire` flag and a use counter, the closer must **store the flag first, then load the counter**, and the releasing user must **decrement the counter first, then load the flag**. Whichever runs second sees the other's write, so the resource always closes. Reading the counter first leaves a window where both sides decide the other will do it, and nobody does. Closing twice must be harmless. Hold the slot's lock through the close, so a new start waits for the old one to be gone.

*LLM Hub, 2026-12-20: one sandboxed agent process per chat. Closing a folder key had to shut that chat's process at once when idle, or when its reply ended. A reviewer caught the first version reading the counter before storing the flag.*

## The race in the first version

```text
closer:  turns.load() == 1            -> "busy, mark it"
user:    turns.fetch_sub(1)  -> 0
user:    retire.load() == false       -> "not retired, leave it open"
closer:  retire.store(true)           -> too late: nobody closes it
```

The resource stays open, still holding what was supposed to be closed (here, a folder still mounted, and any background job still running), until something else touches it.

## The order that holds

```rust
// closer, holding the slot lock
up.retire.store(true, SeqCst);
if up.turns.load(SeqCst) > 0 {
    return Closes::AfterUse;            // the last user will see the flag
}
let gone = slot.take();                 // still holding the lock
gone.close().await;                     // a new start waits on the lock meanwhile

// the user's guard, on drop
let left = up.turns.fetch_sub(1, SeqCst) - 1;
if left == 0 && up.retire.load(SeqCst) {
    spawn(async move { up.close().await });
}
```

With sequentially consistent atomics, the two pairs of operations cannot both miss: either the closer's load sees the decrement (and closes now), or the user's load sees the flag (and closes on release). Sometimes both do, so `close` must be idempotent: the process lock serializes the two calls, and a second `kill` on an exited process is a no-op.

Two companions:

- **Mark it unusable as well as closing it.** The lookup that hands the resource to new users skips one whose flag is set, so a user arriving between "flag stored" and "closed" gets a fresh one rather than the retiring one.
- **Keep the lock through the close.** Releasing the lock before awaiting `close()` let a new start find the slot empty and start a second instance on the same files while the old one was still saving.

## Related

- [claim-before-the-first-await.md](./claim-before-the-first-await.md): the same family of check-then-act windows around an `await`.
- [restartable-task-generation-counter.md](./restartable-task-generation-counter.md): a counter that makes a stale worker notice it was replaced.
