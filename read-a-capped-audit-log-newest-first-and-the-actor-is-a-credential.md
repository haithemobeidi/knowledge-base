---
stack: [zendesk, intercom, audit-logs, debugging, customer-support]
kind: gotcha
last_verified: 2026-11-23
---

# A capped audit log read oldest-first reports a false zero, and the "actor" in an audit is a credential, not a person

**One-liner:**
- **Newest first:** an audit log that stops paging after a few hundred rows, read oldest-first, ends before the period you care about and reads as "nothing happened". Read newest-first and check that the last row's date reaches back past the window.
- **The actor is whoever's credential made the call.** An integration acting with an admin's token shows up as that admin. Before saying "a person switched this off", check whether a tool uses that person's credential.
- **A remembered vendor answer is a hypothesis.** Check it against the data before repeating it; here the data that disproved it was already in hand.

*A Zendesk account with Intercom's Fin connected, 2026-11-07 and 11-23. Both were caught only when the support lead's firsthand account contradicted the claim.*

## The false zero

- Zendesk's account audit log stopped paging at about 600 rows. Read oldest-first, the last page ended in July, so "changes during the November pause" counted as zero.
- Read newest-first, and before reporting a count, check the date of the last row read. If it doesn't reach the start of the window, the count is unknown, not zero.

## The actor is a credential

- A trigger being switched on and off was logged under an admin's name. It was the AI vendor's Pause button, which toggles the trigger through the integration's connection.
- The same integration's API writes to tickets (fields, statuses) also appear as that admin, because the integration holds the admin's token. An audit therefore says a person changed a field when the AI agent did.
- So, for every "who did this?" read: list the integrations and whose credentials they use, and treat that admin's name as "this person or any of those tools".

## A remembered vendor answer

- The team had an old note from the vendor saying the agent never stops. The support lead pauses it by hand every evening. The audit rows above showed it, and the claim was repeated anyway because it came from memory, not from the data.
- Label vendor answers and old notes as hypotheses, and check them against the live config or the audit before relying on them.

## Related

- [[zendesk-agent-drafts-and-api-writes]]: per-ticket audits and `via.source` for rule-made changes.
- [[default-status-filter-hides-the-proof-a-fix-worked]]
