---
stack: [zendesk, intercom, fin, customer-support, llm-agents]
kind: gotcha
last_verified: 2026-12-23
---

# Helpdesk AI agent rules: replay a miss in the vendor's preview, match the people who actually write in, and order word-list triggers

**One-liner:**
- **Why it did or didn't escalate:** replay the customer's message in the vendor's preview with a fake sender and read which guidance it says it followed. Check whether that guidance was edited after the live answer before calling it a miss.
- **White-glove routing by sender misses the tickets that matter:** the customer's own staff write in and the account's usual contacts are only on CC. Match the people who send.
- **Word-list "customer says it's fixed" triggers fail both ways,** and a trigger that strips state tags on reopen can run first and remove the tag the solve trigger needs. Order matters as much as the words.

*A support team running Intercom's Fin as the first answer on Zendesk email tickets, 2026-11-19 to 11-24. Each finding came from a real ticket, checked against the ticket audits or the vendor's own preview.*

## Replay the miss in the preview

- Fin's Email Preview (Train > Escalation, the eye icon) shows "<agent> followed the Guidance below: <name>". It was the only place that named the guidance applied, without touching a live ticket.
- An attribute rule with the same name as the customer looked like the cause. It wasn't: the real path was a guidance item a manager had edited that morning, after the live answer went out. Compare the guidance's edit time with the ticket's before calling it a miss.
- The same message got a different customer-type classification across two runs. One miss, or one pass, proves little; replay twice.

## Writing guidance that fires: lead with the customer's situation, test the draft in Preview

*Same team, 2026-12-17: rewriting a "don't guess, ask first" guidance item after a customer complained the AI kept guessing.*

- **The first sentence decides whether the item is applied.** Fin picks guidance by how relevant it looks to the message. Two drafts that opened with the condition in the agent's terms ("If the customer's message does not contain enough information to identify the issue...") were skipped in Preview, and the agent kept guessing at causes. The draft that worked opened with the trigger in the customer's terms ("When a customer reports a problem, an error, something not working, or a page they are seeing...") and then said exactly what the first reply may contain.
- **Say what the reply must contain, not only what to avoid.** "Your first reply must contain only: one or two questions... and this line" held; "don't guess" alone didn't.
- **Preview runs unsaved and unpublished edits,** and its "followed the Guidance below" line shows whether the new text was used. Test three message types before publishing: a problem report (should ask), a how-to question (should answer straight away), and one that other guidance should hand off.
- **Article links can come from somewhere else.** Links kept being attached after the guidance said not to link articles in the first reply: they seem to come from the content source or citation settings, not from guidance. Unconfirmed; look there before rewording again.

## White-glove routing: match who sends

- An escalation rule listed a building's management team by email. The account's CTO then saw the AI agent answer a tenant's request: the tenant's office manager had written in, and the building team was only on CC.
- Match the people who send, not the people who usually reply. When one slips through, read the missed ticket's requester and CCs before adding names.
- Fin's rule editor stopped accepting an 11th OR condition in one group, so the overflow went into a second rule. Observed, not found in the docs.

## Word-list auto-solve triggers, and their order

- "I didn't have a chance to check, but it worked": a negative word in an unrelated clause blocked the solve.
- A reopen-cleaner trigger that strips state tags ran before the "confirmed fixed" trigger in the same cycle and removed the tag it needed, so the solve never fired. Zendesk runs triggers top to bottom, so the fix was moving the solve trigger above the cleaner. Untested until a real reopen comes through; read that ticket's audit when it does.
- Wording rules need both kinds of test message: the plain ones that should solve and the mixed ones that shouldn't.

## The agent's own follow-up can fire after a person solves the ticket

Fin's built-in follow-up went out about 20 hours after its last reply although a person had solved the ticket by hand the afternoon before. Seen on three tickets in all (two in November, one in December). It runs on the vendor's timer, not on the helpdesk's status. Give any rule that reacts to the agent's messages a "status less than Solved" condition, or that late follow-up can move a finished ticket back to Pending; with the condition in place, the ticket stayed Solved.

## Related

- [[zendesk-agent-drafts-and-api-writes]]: reading audits to see which rule fired.
- [[backtest-an-ai-drafting-agent-on-past-tickets]]
