---
stack: [jira, data, apis]
kind: gotcha
last_verified: 2026-12-11
---

# Jira: a search by key returns a moved issue under its new key, so a join on the old key misses it

**One-liner:** `key in (A-1, B-2, ...)` resolves an issue that was moved to another project and returns it with its new key; compare the keys you asked for with the keys you got, and keep an old-to-new alias map before joining anything on the key.

## Where it showed up

Building an index of 257 issue keys found in support tickets (product ideas and bugs), read through Jira's REST search (`POST /rest/api/3/search/jql`, `key in (...)`, 50 keys a call, read-only). The search returned 257 issues, the right count, but one requested key was missing and one unrequested key was present: the bug had been moved into the product-ideas project and renumbered. Fetching the old key directly (`/rest/api/3/issue/<old key>`) returned the issue with its new key, which confirmed the move.

## The fix

- After each search, diff requested keys against returned ones. A matching count proves nothing.
- For each missing key, fetch it directly; if it comes back under another key, record `old -> new`.
- Rewrite the old key to the new one in whatever references it (here, the ticket-to-issue map), and note the rewrite in the data file so nobody "fixes" it back.

## Related

- [[formatting-lost-in-transit-csv-colors-and-jira-smart-links]]: another Jira surprise in support work.
