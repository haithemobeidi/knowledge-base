---
stack: [ux, animation, react, error-handling]
kind: pattern
last_verified: 2026-12-20
---

# When a recovery feels abrupt, add an arrival, not a wait: a screen should not perform work that is not happening

**One-liner:** "it pops back too suddenly" is a true observation and "show a loading screen" is the wrong cure; bring the thing back with the motion the app already uses for arriving, show a real loading screen only where something really loads, and give a retry that fails its own small, honest answer.

*Playmoir desktop, 2026-12-20. An error card's "Try again" redrew a broken screen instantly. The owner, on seeing it: could there be "one of those loading screens like 'repairing your memories'" instead of the screen "instantly appearing"? What was built instead, and approved by feel in the running app, is below; each part was measured frame by frame.*

## Why not the loading screen

Three reasons, each of which would hold in another app:

1. **The words would say the opposite of the card.** The card's one job is "your data is safe". "Repairing your memories" tells the user their memories were damaged. Nothing is repaired; a view is drawn again.
2. **The wait would be invented.** The retry takes no time. A screen that stays up for effect is a delay added on purpose, and users learn to distrust progress they cannot explain.
3. **It makes the bad case worse.** When the fault is real, the retry fails again. Instantly, that costs nothing. Behind a loading screen, the user watches "repairing…" and lands on the same card.

## What fixes the feeling

The complaint was about the swap, so fix the swap:

- **One screen comes back the way screens arrive.** The retry runs inside the app's normal screen cross-fade, and the remounted screen plays its normal entrance. The card fades as the content rises. No time is added. (A remounted screen fills in as its data loads, so the entrance has to wait for the content by the clock: see [an-entrance-that-waits-for-n-stable-frames-waits-a-different-time-on-every-monitor.md](./an-entrance-that-waits-for-n-stable-frames-waits-a-different-time-on-every-monitor.md).)
- **A real restart gets the real loading screen.** When the whole shell has to start again, the app's own start splash comes over the card, the shell returns under it once it is fully opaque, and it leaves as at a real start. Its line ("Waking your memories…") is true there, because the app is starting. Reloading the app already went through it.
- **With motion disabled, skip the cover entirely.** With every fade at zero, a cover screen cuts in and out: a dark flash of a fifth of a second. Under that setting the shell simply returns.

The rule for any "make this less abrupt" request: add an arrival, never a delay; and write a loading line only where something is loading.

## A retry that fails needs an answer too

The first cut left a failed retry looking like a blink: the card faded out and straight back in. Two mechanisms, both worth knowing:

- **React mounts a new fallback every time a boundary catches again.** After `reset()`, if the children throw again, the boundary does not keep its old fallback element: it force-unmounts what was there and mounts the fallback fresh. So any mount animation on the card replays, and the "same" card is a new DOM node. (Seen as the card's opacity going 1 → 0 → 1 across a retry.)
- **The cross-fade runs whether or not anything changed**, so it faded the old card into its own new copy.

The fix, tuned by the owner by feel ("a little vibration, back and forth … subtle and maybe a bit on the slower side"):

- Call the cross-fade off once the update has landed and turned out to change nothing: `ViewTransition.skipTransition()`, from inside the update callback, after the synchronous state change. The wrapper takes an optional `changed()` and skips on `false`. Whether the retry worked is read from a small component rendered beside the screen's content: it mounts only when the content does.
- Tell the card it is back (a prop set when the retry count is above zero, cleared when the content mounts), so it does not settle in as if new. It stays solid and shakes its head once: about 5 px one way, 4 back, then 2.5 and 1, over 1.1 seconds. The owner's reference: if a hard shake does its back-and-forth in 0.75 s, this one takes 1 to 1.25. Slower reads as gentle.
- Give that animation a fixed length rather than a motion token. A "reduced motion" setting that halves the tokens would turn it into the hard shake. With motion off it does not play; the button's own press is the answer. No exception "because it is an error": the people who need that setting are bothered most by side-to-side motion.

## How it was checked

A per-frame sampler started just before the click, recording the card's opacity and horizontal offset, the screen's entrance phase, how many of its items had arrived, and whether a view transition was running. That is what showed the remount (opacity 1 → 0 → 1), the entrance starting before the content had arrived, and, after the fix, a card present at full opacity on every frame with no transition running.

## Related

- [crossfade-luminance-gap-and-view-transitions.md](./crossfade-luminance-gap-and-view-transitions.md): the cross-fade itself, and calling it off.
- [quiet-hover-expressive-click.md](./quiet-hover-expressive-click.md): spend motion where it carries meaning.
- [replay-an-entrance-animation-as-a-loop.md](./replay-an-entrance-animation-as-a-loop.md): the other way a remount blinks.
- [verify-motion-frame-by-frame.md](./verify-motion-frame-by-frame.md).
