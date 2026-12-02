---
stack: [polar, payments, subscriptions, marketing]
kind: gotcha
last_verified: 2026-12-01
---

# A free-access key on Polar: only a 100% "forever" code skips the card; cancel at period end to make it a year

**One-liner:** a Polar discount code is the simplest "key" for giving someone a paid plan free (no app code: they type it in your normal checkout). But a 100% code whose duration ends ("once", or "repeating" N months) still collects a card and charges full price when it runs out. Only **100% off, duration forever** skips the card. For a gift that ends, use a forever code and set the redeemed subscription to cancel at the end of its period the same day.

*Playmoir, social track, 2026-12-01. Verified against Polar's discounts doc and its source, then end to end: the founder redeemed a test code in the app; the checkout showed $0 and went through with no card, the webhook reached the server in two seconds, and the entitlement ran a year out.*

## The mechanism

- Polar's docs: "Free products and 100% forever discounts never ask for a card." Its source decides "future charges" from the discount: only `duration == forever` at 100% (10,000 basis points) counts as none. For a recurring product with future charges, the checkout requires a payment setup even when today's total is $0.
- "Once" covers the first billing cycle only. On a yearly product that is a free first year, then the full yearly price on the saved card (Polar emails a reminder before a yearly renewal).
- The checkout still SHOWS the card fields on a forever code. The total drops to $0 once the code is entered and it goes through without one. Tell the recipient that, or they will think a card is required.

## How to set one up

- 100%, forever, restricted to the yearly product (one renewal event a year instead of twelve), maximum redemptions 1, per customer 1.
- Codes are alphanumeric only: a hyphen fails validation ("Code must contain only alphanumeric characters"). Add a few random characters so the code cannot be guessed before its owner uses it.
- Restrict it to one product and the email must say which plan to pick: on the other plan the code is "not valid".
- When the code shows 1/1, open that subscription and set it to cancel at period end: it ends after exactly one year and never bills.
- An organization access token made for checkouts usually lacks the `discounts:write` scope (403 `insufficient_scope`); make codes in the dashboard rather than widening the server's token.
- The webhook carried the checkout's metadata as usual for the $0 subscription, but the docs do not promise it: test one redemption before sending codes out.

## Related

- [byo-api-key-client-direct-tier.md](./byo-api-key-client-direct-tier.md): another way to hand out access without a payment.
- [creator-gift-up-front-never-after-the-review.md](./creator-gift-up-front-never-after-the-review.md): giving the key to a reviewer.
