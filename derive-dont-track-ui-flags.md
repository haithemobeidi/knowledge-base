---
stack: [react, frontend, state-management, data-modelling]
kind: pattern
last_verified: 2026-12-20
---

# State with N reset paths WILL get stuck — derive it instead

*(Written first about UI flags; the same shape shows up in the database, see "The same shape in your data model" below.)*

**One-liner:** if a boolean UI flag has to be explicitly cleared on more than a couple of exit paths (back button, Escape, outside-click, nav-away, a cancel button, a race with another action...), it will eventually get stuck true on whichever path someone forgets to wire up. The fix isn't "find and patch the missing path" — it's eliminating the reset action entirely by **deriving** the flag from state that's already correctly maintained elsewhere.

## The failure shape

A flag like `modalObscuringBackground` or `detailViewBlockingLibrary` starts as its own `useState`, set `true` on open and expected to be set `false` on close. Fine, until close turns out to have more than one door:

- Back button
- Escape key
- Clicking outside
- A sidebar navigation that jumps away without going through the normal close handler
- Browser/router `popstate`
- A "quit" or "cancel" ritual with its own code path
- A race: the user triggers a new open while an old close is still mid-animation

Every one of these needs to remember to clear the flag. Miss any single one and the UI gets stuck in the blocked/obscured/locked state — usually intermittently, usually only on the path nobody tested last, and usually patched 3-5 times across separate sessions because each fix addresses the ONE path that was just discovered broken, not the shape of the bug.

## The fix: derive, don't track

Ask: is there already OTHER state in the component that's true exactly when this flag should be true, and false exactly when it shouldn't? If yes, delete the flag and compute it:

```ts
// BEFORE — an independent boolean every exit path must remember to clear
const [obscured, setObscured] = useState(false);
// ...open path: setObscured(true)
// ...close path A: setObscured(false)
// ...close path B: (forgot!) — obscured stays stuck true forever

// AFTER — derived from state that's already correctly set/cleared elsewhere
const obscured = selectedItemId !== null && !isClosing;
```

`selectedItemId` and `isClosing` both already have to be correct for the rest of the feature to work (the detail view can't render without `selectedItemId`; the close animation can't run without `isClosing`). Riding on state that already has to be right means there's no THIRD piece of state that can independently drift out of sync — the "forgot to clear it on path N" bug class is structurally impossible, because there's no clear-action left to forget.

## The same shape in your data model: derive invalidation, don't handle it

The principle isn't about React, or booleans, or even UI. It's about **any stored fact that N different code paths are each responsible for clearing.** The database version is the same bug with a longer memory: a stale flag in a component dies on refresh, a stale flag in a row is wrong forever.

The canonical shape: a feature that promises "remind me about this in two weeks — unless I come back on my own first." The obvious implementation stores `remind_at` and then has to *notice* the coming-back:

- a listener on the app's own "user did the thing" path
- another on the background/OS watcher that detects it happening outside the app
- another on a manual entry the user creates by hand
- another on the sync path, because it might have happened on their other device
- a scheduled job to clean up reminders that are no longer relevant
- and a race to reason about, between "they came back" and "the reminder fired"

Six things to get right, and every one you miss produces the exact failure the feature exists to avoid: nagging someone who already came back.

**The derived version stores one more timestamp and deletes all six.** Alongside *when it fires*, store *when the promise was made*:

```sql
-- reminder_at      when the nudge should surface
-- reminder_set_at  when the user asked for it

-- "is this reminder still valid?" — no listener, no job, no race
WHERE reminder_at IS NOT NULL
  AND (last_played_at IS NULL OR last_played_at <= reminder_set_at)
```

`last_played_at` was already maintained, for other reasons, by machinery that already had to be correct. Coming back moves it past `reminder_set_at`, and the reminder stops being valid **by construction** — not because anything observed the return and reacted to it.

What this buys, beyond fewer lines:

- **No missed events.** There is no subscriber to forget to register on the seventh path that means "came back."
- **No cleanup job.** Invalid rows aren't garbage to collect; they're just rows the predicate stops matching.
- **No race.** "Came back" and "fired" can't interleave wrongly, because firing is a read of current state rather than a scheduled action queued in the past.
- **Retroactively correct.** Rows written *before* the feature existed evaluate correctly the moment the column lands — an event-driven design can only ever know about events that happened after you started listening.
- **Free across devices.** Two timestamps replicate through whatever sync you already have. An event-driven version needs the *event* to reach the other device, which is a much harder thing to guarantee than a value.

### The recipe

When you're about to write "on X, clear Y," stop and ask two questions:

1. **Is X already recorded somewhere durable?** Usually yes, and usually as a timestamp you already keep — `last_seen_at`, `updated_at`, `last_login_at`, a status column, a monotonically increasing counter.
2. **Can Y be re-expressed as a comparison against it?** If so, store whatever anchor makes the comparison possible (typically "when this rule was established") and delete the clearing logic entirely.

The cost is usually one extra column. The saving is every future path that would otherwise have had to remember to clear it.

### When it doesn't apply

- **The invalidating event leaves no durable trace.** If nothing records that X happened, there's nothing to compare against, and you genuinely need to observe it. (Consider recording it — a timestamp column is cheaper than a subscriber network.)
- **You need "exactly once" semantics.** Derived validity is a predicate, so it's naturally idempotent and stateless; if the thing must fire exactly once and never again, you still need to record the firing.
- **The comparison gets expensive at scale.** A predicate over an unindexed column on millions of rows is worse than a maintained flag. Index it, or accept the flag with its N paths — but make that a measured decision, not the default.

## When this applies

- The flag is a pure function of state you already track for other reasons (existence of a selection, an in-progress-transition marker, a count being zero/non-zero).
- You've already found yourself patching "flag stuck true" bugs more than once for the same flag — that's the signal the tracked-boolean approach has structurally too many exit paths, not that you haven't found the last one yet.

## When it doesn't apply

- The flag genuinely carries information no other state has — e.g. "the user explicitly dismissed this warning" isn't derivable from anything else; it has to be its own tracked fact (and in that case, the number of paths that can SET it is usually small and well-defined, unlike close/exit paths which tend to multiply over a project's life).
- Deriving from multiple fast-changing pieces of state can occasionally introduce a one-render flicker if they don't update atomically — verify the derived value is correct across a render, not just eventually-consistent.

## How to spot candidates in an existing codebase

Grep for `useState` booleans whose setter appears in more than 2-3 distinct call sites/handlers within the same feature. That fan-out is the tell — a flag set/cleared from many places is a flag one of those places will eventually mis-handle. Check whether the same true/false shape already exists as a computable expression over other state before adding yet another explicit clear call to the newest exit path.

## Same ask, two surfaces: saving the form closes the prompt (2026-12-20)

A one-tap prompt ("How did your last session feel?", six chips on a game's page) and a full form (the session's own writing form, which has the same six chips in it) asked the same thing. The prompt was answered only by a feeling, so someone who wrote the session and picked none saw the prompt come back as the form left, and a tap then made a second record beside the one they had just written.

The fix is this article's rule applied to a prompt: **the prompt is derived from the data, and writing the record is an answer.** "Is there an entry at or after the event the prompt is about?" closes it, whether or not the form's own picker was used. The form was the ask; asking again seconds later reads as a nag, and it happened on only one of the three ways to reach the form, so the same act ended differently depending on how the form was opened.

- **Nothing about the visit is remembered.** No "asked on this visit" flag to reset on every way out, and every device agrees because they read the same rows.
- **One visit-scoped exception, the user's own undo.** A value the user takes off stays offered until they leave, so it can be put back. That is this article's "when it doesn't apply": an explicit act is not derivable.
- **A tap that still reaches a written record lands on it**, never beside it. With the prompt hidden this is only the click that beats the redraw, but it is the difference between one record and two.
- **Mock the leave as an A/B walked on the real flow.** The two candidates (the prompt stays for the rest of the visit, or goes at the save) turned out to differ on one path of three; seeing that in a walkable mock is what settled it, and it reversed the designer's own first pick.

**The follow-on, found the same day:** once the prompt no longer asks again, the record is the only place left to give the skipped value, so the control has to be where people look for it. A quiet pill beside an open record was there all along (12px, dashed, above the capture), and the person who had ruled it did not see it: they opened Edit, found only the text fields, and asked for the option to be there. It is now a field inside Edit as well, writing through the same rule as the pill. Do not swap the pill out while editing to avoid showing two controls: on a record with no other tags, the pill's line opened and shut above the fields and moved them under the pointer (caught in review).

**State the rule as when it SHOWS, not as a list of when it hides (the same day, hours later).** The prompt's condition had grown as exceptions, each ruled and built by itself: not on the visit a game's close opened, not while the form is open, not once the play is written about with no feeling. The list missed a state: the play answered with a feeling AND words, on a game with too few feelings for its chart. There the prompt doubled as the chart's stand-in, so once answered it stood for good, reading "Your last session felt X", and nothing the person could do removed it. Two rules built hours apart then fought in that state: writing with no feeling hid the prompt, and adding the feeling afterwards (through the new field inside Edit) brought it back.

The owner found it with one question, "when does this go away?", and the honest answer took a table. The fix was the positive rule, in their words: it is there only while nothing is recorded, or while a feeling is all there is. One derived flag replaced the hole, and the prompt's own component lost three states that could no longer be reached.

- **Two tests for any prompt:** can you say in one sentence when it shows; and can the person always make it leave by doing what it asks?
- **A stand-in for an empty slot needs its own leaving rule.** "Until the real thing arrives" can be never.
- **A new way to give a value must be checked against every rule that reads the value's absence.** The Edit field was measured on its own page and passed; what it did to the prompt above it was never looked at.

---
*Generalized from a real recurring bug (5+ patches across sessions before the structural fix) — the tracked flag was a "library view is obscured/blurred behind an open detail panel" boolean with 8 separate paths that could close the detail. Replaced with `selectedId !== null && !closing`.*
