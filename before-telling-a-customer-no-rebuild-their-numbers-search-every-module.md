---
stack: [customer-support, debugging, reporting]
kind: pattern
last_verified: 2026-12-01
---

# Before telling a customer they're wrong or it can't be done: rebuild their numbers as of their date, search every module, and find every use of an error string

**One-liner:** three checks that each turned a wrong answer into a right one.
- **Their numbers don't match yours:** rebuild the counts as of the day they most likely ran the report (month end) from the items' timestamps. Dashboards show each item's status today.
- **"The product can't do X":** search the help center for X's nouns across every module (dashboards, insights, analytics, reports), not only the one the customer named.
- **"This error means Y":** find every place the message text is used, and whether the server can return it, before naming the step that failed.

*A support team for a property-management platform, 2026-11-19 to 11-25. Each was caught by the lead asking "are we sure?" or by a past ticket.*

## Rebuild their numbers as of their date

- A building's example said 117 work orders, 107 completed (91%), 4 maintenance items open. The live dashboard said 114 completed and 0 open.
- Counting only the items finished before Oct 31 gave exactly 107 and 4. A second guess (they ran it today) was ruled out by the same timestamps.
- The gap wasn't an error in their numbers. It became a feature request (a month-end snapshot), not a correction.

## Search every module before saying no

- A drafted reply said no report combines work orders and planned maintenance. The vendor's article on dashboards listed both as data types for one board.
- The customer named the reports module, so that was the only one searched. Search by the nouns of what they want, across every area that shows data.

## Map an error string to every use

- First claim: "this message means single sign-on failed". The app's code used the same text for a failed emailed code, a failed reset request and the sign-on return page, and an old ticket showed it after an emailed code.
- What placed the user on the sign-on step was the screen around the message plus the server log, not the message.
- Search the bundle or codebase for the literal and its constant, list every path that shows it, then pick the one the other evidence fits.
- **The same goes for a cause you're about to write to the customer** (Dec 1). A mobile pass showed "pending" with the app's general "couldn't complete Wallet setup" message. A draft told the user it "hasn't been activated in the building's access system, so it isn't an issue with your phone" and sent the case to the integrations team. The lead asked "are we sure?" The vendor's own notes say pending often just means setup didn't finish, so neither claim was proven. The fixed reply stated only what was known. It asked the building's team (already on the email) to take the documented first step: check the user's record in their system, then remove and re-add the credential. Integrations is the step after that.
- Follow the written escalation order, not the most technical-sounding owner. Before naming who acts next, check which earlier step hasn't been done.

## Related

- [[backtest-an-ai-drafting-agent-on-past-tickets]]
- [[supervised-support-agent-modular-knowledge-and-earned-autonomy]]
