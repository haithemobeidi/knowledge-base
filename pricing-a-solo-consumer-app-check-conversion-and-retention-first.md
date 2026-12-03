---
stack: [pricing, monetization, subscriptions, indie]
kind: decision
last_verified: 2026-12-03
---

# Before choosing "free tier + subscription" for a solo consumer app, run the conversion and retention numbers; and read a benchmark's method before treating its buckets as a price effect

**One-liner:** RevenueCat's State of Subscription Apps 2026 puts download-to-paid at 2.6% on iOS and 0.9% on Google Play (gaming 1.3% and 0.4%), and yearly plans keep a median 28% after year one. So a free tier needs roughly 40 to 250 free users per payer, and a monthly subscriber is worth about 1.4 one-time sales over their life. A one-time sale keeps money from every buyer. Second lesson from the same day: GameDiscoverCo's "0.15x, 0.10x for games over $10" wishlist-to-week-one figure says outright "we didn't look at price"; it sorts games, and cheap games differ in more than price. Using it as elasticity ("$9.99 earns more per wishlist") was wrong and had to be retracted.

*Playmoir, 2026-12-03: choosing a Steam price ($14.99, two weeks at $9.99 to launch) and a $29.99 yearly Cloud Pass. Sources and the full math: Playmoir's `docs/notes/steam-pricing-2026-12-03.md`.*

## The numbers (verbatim from RevenueCat 2026)

- download-to-paid: "2.6% iOS vs. 0.9% Google Play"; gaming: "1.3% on iOS and 0.4% on Google Play"
- "annual Y1 median retention is 28%"; monthly plans keep "7.4–9.2%"

## How it decided

- Things that cost money with use (sync, AI) went into a yearly pass; things that run locally stayed in the one-time app.
- The free tier was not the funnel: at 0.4-1.3% conversion it would have needed tens of thousands of active free users to pay for one person's time.

## Reading benchmarks

Before turning a gap between two buckets of a benchmark into a lever, find its method line. If it says it sorted rather than varied the thing you care about, it shows correlation across different products, not what happens when you change your price.
