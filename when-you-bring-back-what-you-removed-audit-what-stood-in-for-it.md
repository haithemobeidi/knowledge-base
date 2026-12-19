---
stack: [ux, design, process, layout]
kind: gotcha
last_verified: 2026-12-18
---

# When you bring back something you removed, audit what was built to stand in for it

**One-liner:** Removing a block makes its neighbours absorb its job; restoring the block later leaves them repeating it, and the repeat is in no diff.

*Found 2026-12-18 on a game journal's game page, by the product owner looking at the built page: "where you left off is the same exact as last time".*

## What happened

The page once led with a "Previously" block. A redesign dropped it, because the newest row of the list under it said the same thing. So that "where was I, what was I about to do" stayed visible at a glance, a side card was given the place and the milestone on top of the plan it already held. Later the lead block came back (as "Last time", with the list starting one entry later so nothing repeated there). The side card was not looked at: its top half now said the lead entry a second time, right beside it.

## The mechanism

A removal is rarely only a deletion. The job moves: into a neighbour, a chip, a heading, a tooltip. Those stand-ins carry no mark saying why they exist, so a later restore, reasoned about as "add the block back", leaves them where they are. The duplicate is invisible in the change, because the restore never touches the stand-in.

## The fix

- When you restore something, read the commit or the decision that removed it and list what else changed with it: that list is the stand-ins.
- For each one, ask what it would hold had the block never left, and give that half back. Here the card became the plan alone, and lost its old name with it: it could not be called "Where you left off" with no "where" in it.
- Write the reason on a stand-in when you create it ("holds the place because the lead block is gone"), so the next restore finds it by search.
- Look at the page with real data in the state where both show. In a mock with short invented text the repeat is easy to miss; with a real one-line entry both sides read word for word the same.

Related: `keep-a-layout-still-across-content-reserve-the-room.md` (when a state may change a layout at all), `duplicate-classifiers-diverge.md` (the same drift in code).