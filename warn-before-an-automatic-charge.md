---
stack: [any, product, billing, ux]
kind: principle
last_verified: 2026-12-22
---

# Warn before any automatic charge

**One-liner:** An app that bills on a schedule tells the person, inside the app and a few days ahead, that it is about to charge again, one click from where Cancel is. It costs some renewals. That is the point.

*The owner's rule, for every app of theirs that bills. Asked whether an auto-renewing yearly plan should get an in-app heads-up before it charges, knowing it loses some renewals: "yeah the app should warn for sure. i don't want them being charged if they dont' want it, I hate that feeling" (2026-12-22, Playmoir, its DECISIONS 118).*

## Where the question comes from

Judging a purchase flow, the instinct is to look at the paywall: the button, the copy, the price. Run the flow through one test instead, *at which moment do the person's goal and the app's goal come apart, and whom does the design serve at that moment*, and the answer is rarely the paywall. There the person is choosing, with the price in front of them. The divergence is on **renewal day**: the app is paid if nothing happens, and the person who has stopped using it is best served by something happening. Silence on that day is the mechanic, and it works only because it goes unnoticed. A mechanic that only works unnoticed fails the daylight test by construction.

The store's own email is not the answer. It arrives from another sender, in another inbox, and the app has no say in whether it is read.

## The shape that passed

- **One row, in the place the app already puts status**, not a dialog and not a notification: "Your plan renews on Dec 28" with the amount when the store can supply it.
- **Nine days ahead**: long enough to act, inside the window where the date is concrete.
- **Dismissible**, and once dismissed it stays gone for that renewal.
- **One click from Cancel**: the row opens the screen where the plan is managed. A warning that leaves the person hunting for the exit is half a warning.
- **Never for a plan already cancelled.** It has nothing to warn about; telling them it "ends" is a nudge to resubscribe wearing a warning's clothes.
- **Not every month for a monthly plan.** Twelve warnings a year is a nag, and nagging turns a fair mechanic hostile by frequency alone. Warn where the charge is large or infrequent enough to be forgotten (a year), or once after a long gap in use.

## What it is not

- Not a retention surface. No "here is what you would lose", no offer, no discount. The moment it argues for staying, it serves the app again.
- Not a legal minimum. Several jurisdictions require renewal notices for some plans; this rule holds where they do not.

## Related

- [a-privacy-line-with-an-absolute-is-a-claim-to-check-against-what-the-app-sends.md](./a-privacy-line-with-an-absolute-is-a-claim-to-check-against-what-the-app-sends.md): the paywall's own honesty check (its absolutes).
- [selling-a-utility-on-steam-valves-rules-and-the-refund-trap.md](./selling-a-utility-on-steam-valves-rules-and-the-refund-trap.md): what the store itself allows and shows for a renewing plan.
- [pricing-a-solo-consumer-app-check-conversion-and-retention-first.md](./pricing-a-solo-consumer-app-check-conversion-and-retention-first.md): the numbers side of the same plan.
