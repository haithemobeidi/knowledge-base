---
stack: [any, content, desktop, web]
kind: gotcha
last_verified: 2026-12-23
---

# A privacy line with an absolute in it is a claim to check against what the app really sends

**One-liner:** "Nothing left this PC" and "only reads X" are assertions about network traffic: before writing or keeping one, list every outbound call the app and its server make by that moment, then say what happened or name the whole list.

*Found on Playmoir (desktop, 2026-12-22): a first-run page said "No account, no configuration, and nothing left this PC." The owner, reading it in the app: "that is misleading". Checked by reading the code paths named below, not by capturing traffic.*

## What was actually going out

The line was written about one thing (the scan of the local Steam install really is local) and claimed everything. By the time that page shows:

- **An image with a remote fallback.** Covers come from Steam's local cache first; a cover the cache does not hold is fetched from Steam's servers by the game's id.
- **The update check**, a moment after launch and then on a timer.
- **A launch-time usage ping**, on by default, sent before the first screen paints.

Checking the sibling lines the same way found the same shape twice more. A sign-in page said the app "only learns who you are, which games you own, and when you played them", and Home said "Signing in only reads which games you own and when you played them". The server makes four Steam calls on the user's behalf, and one of them reads the achievements they have unlocked. Nobody lied: each line was true of the feature its writer had in mind.

## The check

For every sentence with *nothing*, *never*, *only*, *all*, *just*:

1. Fix the moment the sentence is read (which screen, signed in or not).
2. List what has gone out by then: grep the client for `fetch`, the IPC commands that reach the network, image and font URLs with a remote fallback, the updater, telemetry, crash reporting.
3. List what the **server** does on that user's behalf: every third-party API it calls with their identity. A client-side grep never shows these.
4. If the list is not empty, either **say what happened** ("read on this PC, no account needed") or **name the full list** ("your Steam name, which games you own, when you played them, and your achievements"). Never round it off to an absolute.

## A paywall's absolutes: check them against the server and against the OTHER tier (2026-12-22)

The same shape, in purchase copy, where it costs more: the reader is deciding whether to pay. One pass over Playmoir's paywall (the redesign's sub-phase 14) found five:

| The line | What was true |
|---|---|
| "Unlimited, no limits" | The server holds a 3,000-a-month anti-abuse cap nobody had surfaced. |
| "A recap the moment you stop" | It is made after you save a session. |
| "Runs 3 at a time" | False on the own-key path, which runs one paced worker. |
| "Your whole history is summarized" | Shown even when some sessions had failed. |
| "47 sessions are waiting. Subscribe and we'll catch them up" | The free own-key path does the same catch-up: the count credited the paid path with something both do. |

The method that found them in one sitting:

1. List every *unlimited / no / whole / every / the moment / N at a time* in the purchase copy, the dialog after the purchase, and the settings card that describes the plan.
2. For each, read the **server constant** or the code path behind it. A client grep shows the words and never the cap.
3. Then read the same path for the **other tier**. A benefit the free path also gives is not a reason to buy, and saying it is one is a false claim even when every word is true of the paid path.
4. For end states ("all done", "whole"), find the branch where part of it failed and read what the line says there. Then the branch where **none** of it worked: the rewritten line read "Your history is summarized, all but 5" over "0 sessions done" when every one failed (a free key that has used its day does exactly that), and a reviewer found it a day after the first pass. Write the zero case its own sentence.

A second place the claim can be false without anyone lying: the server can erase the fact the copy depends on. "Your plan ended on the 28th" needs the end date, and a webhook that nulls the date on cancellation makes that state invisible to the client. Check that the state the words describe can still be read after the event.

## Related

- [a-claims-scope-travels-with-it.md](./a-claims-scope-travels-with-it.md): a claim loses its qualifier as it is copied; this is the claim being born too wide.
- [byo-api-key-client-direct-tier.md](./byo-api-key-client-direct-tier.md): the own-key side of the same dialog inherits the provider's terms, which no grep finds either.
- [warn-before-an-automatic-charge.md](./warn-before-an-automatic-charge.md): the purchase flow's other honesty point is renewal day, not the paywall.
- [privacy-shaped-usage-analytics.md](./privacy-shaped-usage-analytics.md): what the ping itself should and should not carry.
