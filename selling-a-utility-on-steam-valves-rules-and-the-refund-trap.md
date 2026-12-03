---
stack: [steam, distribution, pricing, desktop]
kind: reference
last_verified: 2026-12-03
---

# Selling a utility (not a game) on Steam: what Valve's own pages say about categories, fees, refunds and discounts, and the tray-app refund trap to test

**One-liner:** non-game software sells on Steam in listed categories (utilities like Glyphy, Game Diary and Lossless Scaling do). Steam Direct costs $100, recouped after $1,000; there is a 21-day wait and a Coming Soon page of 2+ weeks. Refunds apply to software too: "within two weeks of purchase and with less than two hours of playtime". A launch discount runs 7-14 days at up to 40% and is set before release; raising the base price is barred for the first 30 days and then blocks every discount for 30 days. The trap to test: an app launched through Steam that stays running in the tray may count as "playtime" and burn the 2-hour refund window within a day.

*Playmoir desktop 2.0, 2026-12-03, checked against partner.steamgames.com (doc/marketing/discounts, doc/store/pricing) and Steam's refund page on that date.*

## Rules worth knowing before setting the price

- Recurring billing exists (day, week, month, year). In a free product, "both purchase paths must use Steam Wallet".
- A new release cannot join a Seasonal Sale for its first 30 days.
- Wishlist emails go out at release and for discounts of 20%+ over 8 hours, never twice within 2 weeks for one app.
- An "introductory month at a lower price" is impossible as a discount: list at the real price and launch with a discount.
- GameDiscoverCo 2026: launch week is about 41% of a game's first-year revenue, the first month about 58%. Leave 30+ days between launch and the next Seasonal Sale.

## Before launch

- Test the tray behaviour: launch through Steam, close the window to the tray, and watch the playtime counter. If it runs, buyers lose their refund window without using the app. Not yet tested on Playmoir; the ways out to try are ending the Steam-launched process when the window closes, or running the tray part as a separate process.
