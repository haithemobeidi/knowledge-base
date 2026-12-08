---
stack: [product, data, ranking]
kind: technique
last_verified: 2026-12-07
---

# Rank "how into it you were" by what the user logged in your app, not by the platform's lifetime numbers

**One-liner:** a platform's lifetime statistic (Steam playtime) reaches back years before your app and swamps the signal your app actually holds. Ranking games by hours, words and session density with equal weights put Elden Ring (244 h, two logged sessions) above Final Fantasy IV (15 h, 18 sessions over 33 weeks). Rank by what the user did in your app (how many sessions, how close together, how much they wrote) and keep the platform number as a tie-break only.

*Playmoir desktop 2.0, Pick back up's "deepest first", 2026-12-07; the founder ruled "your sessions lead" after seeing the numbers side by side. A hand computation by the tester matched the shipped order.*

## Shape that worked

`score = ln(1 + sessions) + ln(1 + sessions / weeks) + ln(1 + words / 100) + hours / 100000`: logs so the first sessions count most, a density term for "close together", words for investment, hours too small to matter except on a tie. Show the reason on the card ("8 sessions in 3 weeks") so the order explains itself.
