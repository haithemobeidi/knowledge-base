---
stack: [process, design, product]
kind: lesson
last_verified: 2026-12-15
---

# A feature accepted late leaves the screens you already signed off out of date, and nothing says so

**One-liner:** when a feature joins the plan after some screens are drawn and approved, those screens look finished and are not; the day it is accepted, list every signed-off screen and write on each what the feature changes there, or "nothing".

Playmoir's redesign was mocked page by page. Memoir was drawn and ruled between November 29 and December 1. Two days later the plan took in "how did it feel?", and Home, the game page and the composer were updated as their turns came. Memoir was not. Its spec said "all ruled", its mock's panel said "nothing open on this page", and the port plan even listed "the mood view" among its parts, with no drawing behind the words. It surfaced two weeks later, on the morning it was due to be built, because the spec was read against everything decided since its date.

It costs more than the missing piece. The owner is asked to decide about something they believe is already designed ("how is the design out of date if it's the new design?"), and a settled page opens again.

## Do

- The ruling that accepts the feature carries a line per existing screen: what changes, or "nothing". An empty answer is a real answer; a missing one is the bug.
- Put the date a screen was ruled at the top of its spec. Before building from it, read every decision made since that date, not only the ones that name the screen.
- "Nothing open on this page" means nothing was open when it was last looked at. Treat it as a date, not a state.
- The same read catches smaller drift: two buttons on this page had since become one everywhere else.
