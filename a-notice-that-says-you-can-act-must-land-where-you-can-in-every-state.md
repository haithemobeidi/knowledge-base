# A notice that says you can act must land where you can, in every state

**One-liner:** a "your plan renews, click Manage to cancel" notice is only as good as the screen it opens. List every state that screen can be in while the notice is true, and check that the way out is there in each.

**Where it came from (Playmoir, 2026-12-23 and 24).** The app warns nine days before a yearly plan charges again, and its button opens the backup card, where Cancel is. But the card drew Cancel only while backup was running. Someone who had paused backup was still being charged, would get the warning, and would land on a card with no way to cancel. The renewal date had the same hole: it was only fetched while backup ran, so the warning would not have shown for them at all.

The sibling case came a day later. "Your subscription has ended" was read from a cached answer that signing out does not clear, so one of three screens could still say it, with a Resubscribe button that fails for someone signed out.

**What to do**
1. Write down the condition that makes the notice true (here: *is being charged*), and compare it with the condition that draws the way out (here: *backup is live*). If they differ, the gap is the bug.
2. Fetch the fact on the first condition, not on the second.
3. When several screens say the same thing, put the whole rule, signed-out included, in one hook. Three copies of "ended, and signed in" had already drifted on the first day.

**Not proven:** checked with made-up plan states on the running app; no real renewal or lapse has gone through it.
