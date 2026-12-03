---
stack: [datadog, observability, browser-automation, claude-in-chrome, customer-support]
kind: pattern
last_verified: 2026-12-02
---

# Read an observability tool through the signed-in browser when its API is out of reach

**One-liner:** when the logging tool's API answers 401 to the browser session, open its log search by URL in the signed-in tab and read the rendered rows; the URL carries the query and the time window.

**Where found:** a support session needed to prove what a mobile app and its access-control SDK returned for one user at one minute. Datadog's API returned 401 from the browser (it wants API and app keys), but the support lead's browser was signed in to the web UI. Verified on several tickets the same day.

## How

- Build the Log Explorer URL: `/logs?query=<urlencoded>&from_ts=<ms>&to_ts=<ms>&live=false&stream_sort=asc&viz=stream&messageDisplay=inline&storage=hot`. Epoch milliseconds for the window; times on screen are in the viewer's zone.
- Wait a few seconds, then read `[role="row"]` elements' text. To see a log's attributes, click its row and read the side panel's text (it contains the full JSON, including a nested `result` object).
- Find one user's logs by the attribute the app tags them with (`@usr.id:<id>` here), not by free text: the ID did not appear in message text.
- Redact emails and IPs from what you return; strip query strings from URLs you echo.
- Retention is short (about 15 days on that account), so ask customers for a recent attempt and its time.

## What it proved

- A registration error came from the vendor SDK, not the app: `result.error.code 9002 "Invalid email address"`, four times in 30 seconds, while a working user's setup showed `"Pin has been sent"`.
- An empty search proves nothing until a known event shows up in the same window (see negative-control-before-trusting-a-probe.md): an email the system did send appeared within 2 seconds, so the absence of one for another action meant something.

## Related

- negative-control-before-trusting-a-probe.md
- claude-in-chrome-traps.md
- capture-a-spas-own-api-calls-with-a-fetch-hook.md
