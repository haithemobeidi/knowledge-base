---
stack: [react, hooks, typescript, vite]
kind: gotcha
last_verified: 2026-12-13
---

# A debounced autosave hook has three traps: clearing must cancel the waiting write, the unmount flush needs its own flag, and a "first render" ref gate fails under StrictMode

**One-liner:** a small "save the draft 400 ms after the last keystroke" hook lost words and resurrected saved ones in three separate ways. Cancel the pending timer inside `clear`, give the flush-on-unmount its own `pending` flag instead of reading the timer ref, and detect a change by comparing the value with the last one seen, never with an "armed after first render" ref.

*Found 2026-12-13 in a React 19 + Vite desktop app (Playmoir's entry composer). Each fix was proven in the running dev app by a driven browser at measured gaps (31 ms to 648 ms between the last keystroke and the close), before and after.*

## Trap 1: `clear` that leaves the debounced write waiting

Save the entry, clear the stored draft, close the form. A keystroke's debounced write was still on its timer, fired after the clear, and wrote the just-saved words back: the next open offered to "restore" something already saved.

**Fix:** `clear` is part of the hook, and it cancels the timer and drops the pending value before it removes the stored one. A `clearDraft()` exported beside the hook cannot do that, because it cannot see the hook's timer. Make every caller go through the hook's own `clear`.

## Trap 2: a flush on unmount that asks the timer ref

The hook had two effects: the debounce (its cleanup clears the timer and nulls the ref) and, declared after it, a "flush on unmount" effect whose cleanup said "if the timer ref is set, write now". On unmount React runs a component's effect cleanups in the order the effects were declared, so the first cleanup had already cleared the ref and the flush never ran. Closing the form within the debounce window (Esc 47 ms after the last key) lost the words.

**Fix:** the flush owns its own state: a `pendingRef` holding the value still waiting, set when a write is scheduled and cleared when it lands. The unmount cleanup writes `pendingRef.current` if there is one. It no longer depends on what an earlier cleanup did.

## Trap 3: an "armed" ref as the first-render gate

To avoid writing on mount, the effect skipped its first run with `if (!armedRef.current) { armedRef.current = true; return; }`. In development React's StrictMode runs effects, cleans them up and runs them again on mount, and a ref survives that. The second run saw `armed === true`, treated the mount as a change and wrote an empty draft over a stored one (or stored a wordless draft that was later offered back).

**Fix:** compare values. Keep the last value the effect saw in a ref and schedule a write only when the new one differs. It is true to what "changed" means, it is the same under StrictMode and in production, and it also stops a rerender with an equal value from writing.

Two rules that came with it: a draft that is empty by the form's own definition is removed, never stored (pass the hook an `isEmpty` predicate, since "empty" differs per form), and a hook that offers to restore a stored draft pauses autosave while the offer is on screen, so an unanswered offer cannot be overwritten by the blank form under it.

## Proving the new code is the code running

Vite serves modules with comments stripped. A check that greps the served module for a comment you just added will say the old code is loaded when the new code is. Grep for an identifier the change introduced.

Related: `animation-cleanup-needs-a-timer-not-only-the-finish-event.md`, `restartable-task-generation-counter.md`.
