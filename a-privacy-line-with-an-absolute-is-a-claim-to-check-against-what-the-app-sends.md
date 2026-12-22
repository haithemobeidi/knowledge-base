---
stack: [any, content, desktop, web]
kind: gotcha
last_verified: 2026-12-22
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

## Related

- [a-claims-scope-travels-with-it.md](./a-claims-scope-travels-with-it.md): a claim loses its qualifier as it is copied; this is the claim being born too wide.
- [privacy-shaped-usage-analytics.md](./privacy-shaped-usage-analytics.md): what the ping itself should and should not carry.
