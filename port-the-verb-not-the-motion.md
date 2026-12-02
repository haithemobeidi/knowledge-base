---
stack: [design, ux, motion, cross-platform]
kind: pattern
last_verified: 2026-12-02
---

# Carry a phone's verbs to the desktop, not its motion

**One-liner:** feature parity between a phone and a desktop app is about what you can do, not how it moves. A phone's "the card grows into a banner" is how a detail opens in a single column; on a desktop where the detail already opens beside the list, the same growth repeats what the side column shows and adds motion to an action you repeat all day.

*Found 2026-12-01 in Playmoir's desktop redesign mock, built as an A/B the founder ruled on.*

## What happened

The phones' journal opens a day by growing its strip into the game's banner, rising to the top of the list, the day unfolding under it. The founder asked for the same on the desktop. Built as option A beside today's B (the picked row changes light, not size), A meant five things moving per click (the background, the strip's height, its art widening, the list gliding, the reader rising in the right column) against B's three, and the banner repeated the game and the line that the right column already showed. The founder: "seems kinda pointless to expand the banner but also the phones do it so idk. is it too much animation?", then ruled B: "we get the background, it's not a big action". The phones' exact shape (the day opening in the list, the side column gone) was rejected outright: "don't get rid of the content on the right".

## The rule

1. Write the capability as a verb ("open a day and read it"). Parity means each platform has that verb.
2. Ask why the source platform moves the way it does. On a one-column phone the growing card IS the navigation; on a two-pane desktop the second pane is.
3. Count the motions per action and weigh them by frequency: a thing done dozens of times a session (stepping through days with j/k) should be quiet; save motion for rare, meaningful moments.
4. Mock both as a toggle on real data and let the owner rule. Record the shape difference as a ruling, so nobody later "fixes" the missing animation as a parity gap.

Related: `verify-motion-frame-by-frame.md` (checking the motion you keep), `replay-an-entrance-animation-as-a-loop.md`.
