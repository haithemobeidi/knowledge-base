---
stack: [react, state, debugging]
kind: gotcha
last_verified: 2026-12-19
---

# Two effects that answer one question: the later one overwrites the earlier in the same pass

**One-liner:** When one effect answers a request held in a ref (clears the ref, sets state) and a second effect, declared after it, makes the default choice for the same state, a change that triggers both in one pass lets the second undo the first: it runs with this render's old state in its closure, finds the ref already cleared, and sets the default over the answer. Make it one effect, the request first, and return once it is answered.

## Where it was found, and how it was verified

Playmoir (React 19), 2026-12-19, in the hook that decides which day of a journal is open. A request ("open on this entry") was a ref plus a tick. One effect opened the entry's day once that day was in the filtered list. A second effect kept something sensible open: when no day was open, or the open day had left the list, it opened the newest. Its guard against trampling a request read the same ref.

Asked to open an entry of game B while the list was narrowed to game A, the journal opened B's newest day instead. Asked a second time it opened the right entry, which is what made it look like a timing glitch. Driving the real app over its debug port with five requests alternating between two games showed the rule exactly: wrong on every request that also changed the game, right on every one that did not. After the fix all five were right, and a fresh visit and narrowing the list by hand still opened a day.

## The mechanism

One user action changed two inputs at once: the filter (so the list changed) and the request. In the commit that followed, React ran the effects in the order they were declared:

1. The request effect found the entry's day in the new list, cleared the ref, and called `setOpenDay(day)` and `setOpenEntry(entry)`.
2. The default effect ran next, in the same pass. Its closure still held the previous render's `openDay`, a day of game A that was no longer in the list, so "the open day left the list" was true. Its guard looked for a pending request and found none, because step 1 had just cleared the ref. It called `setOpenDay(newest)` and `setOpenEntry(null)`.

Both sets of updates were batched, and the last write won. State set by an earlier effect is not visible to a later effect in the same pass; a ref cleared by the earlier one is. The guard was reading the one thing that had already changed and deciding by the one thing that had not.

It hides well. When only one input changes, only one effect has work to do, so every single-cause test passes. And the second attempt succeeds, because by then the first input is already where it should be.

## The fix

One effect for one question, ordered by priority, returning as soon as it has answered:

```ts
useEffect(() => {
  if (!list) return;
  const pending = pendingRef.current;
  const asked = pending && list.find((d) => d.rows.some((r) => r.id === pending.entryId));
  if (pending && asked) {
    pendingRef.current = null;
    setOpenDay(asked.id);
    setOpenEntry(pending.entryId);
    return; // the request has the last word
  }
  if (openDay !== null && list.some((d) => d.id === openDay)) return;
  setOpenDay(list[0]?.id ?? null);
  setOpenEntry(null);
}, [list, pendingTick, openDay]);
```

Merging the two effects changes how many hooks the custom hook calls. Reload the page before testing it: a hot swap of that edit puts the mounted screen on its error card ([a shared dev app is shared state](./a-shared-dev-app-is-shared-state-between-ai-sessions.md), "A changed hook list").

## How to spot it elsewhere

- Two effects in one hook call the same setter.
- One of them guards on a ref that the other one writes.
- The bug needs a compound action (a filter and a selection, a navigation and a focus request) and goes away on a retry.

Test it by alternating: make the request with and without the other input changing, several times in a row. A failure that tracks "did the other input change" is this bug.

Related: [a one-shot signal must name its recipient](./a-one-shot-signal-in-shared-state-must-name-its-recipient.md), where a request is answered by the wrong component rather than overwritten by the right one.
