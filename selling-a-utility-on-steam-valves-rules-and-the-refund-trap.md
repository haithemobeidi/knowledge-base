---
stack: [steam, distribution, pricing, desktop]
kind: reference
last_verified: 2026-12-22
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

## Selling a yearly pass beside the app

*Added 2026-12-22, read on Valve's pages that day (doc/store/pricing/subscriptions, doc/features/overlay, doc/store/application/dlc, doc/features/microtransactions, the ISteamUser and ISteamMicroTxn web APIs, the Review Process page). The quotes are Valve's.*

Three shapes exist for "the app once, then a pass each year", and Valve steers away from the first:

- **In-app recurring billing** takes a `Year` period, for "a game or software". But: "Recurring Subscriptions is not a fully supported feature", "we urge you to consider whether recurring subscription is really the right path for your product", and "we do not support increasing the price of a recurring subscription". The developer supplies the amount and currency for each agreement (Steam converts on a mismatch) and polls `GetReport` for cancellations. The purchase window is the Steam overlay, and "The overlay is automatically disabled for 'Software' app types" (a checkbox in Steamworks turns it on; whether it attaches to a web-view app needs a test). A browser route (`usersession=web`) exists.
- **A DLC.** "Once owned, downloadable content is treated as an integral part of the game": nothing on the page describes an expiry or a term. The server's `CheckAppOwnership` returns the time the DLC was acquired, so a twelve-month term is the developer's to count and enforce. A utility on the Store sells exactly this ("This DLC gives you access to ... Premium for 1 year", with a two-year one beside it). No automatic renewal; an owned DLC presumably cannot be bought twice, so each year needs its own (an inference, not Valve's words). A DLC gets Steam's regional prices, its own discounts, bundles with the app, and a place on the app's Store page.
- **A Store-page Subscription Plan** that renews (seen at 12 and 24 months on 3D software). Steam Support documents it for buyers; no developer page on getting one was found. Ask Steamworks support.

Whatever the shape:

- **Never type a price into the app.** A server call, `GetAppPriceInfo`, returns the buyer's own localized price for an app or DLC id; or show none and let Steam's page or purchase window show it. A fixed dollar figure is wrong in every other currency and during every sale.
- **The "buy" button opens Steam.** `ActivateGameOverlayToStore(id)` in the overlay; a `steam://store/<id>` address when the overlay is off.
- **A Steam build takes payment through Steam only**: "make sure that Steam Wallet is supported, and that you don't link to other stores or payment methods".
- A Season Pass is not this: it is a promise of future DLC, offered "in a few rare cases" to established partners.

## Before launch

- Test the tray behaviour: launch through Steam, close the window to the tray, and watch the playtime counter. If it runs, buyers lose their refund window without using the app. Not yet tested on Playmoir; the ways out to try are ending the Steam-launched process when the window closes, or running the tray part as a separate process.
