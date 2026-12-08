---
stack: [steam, images, css, design]
kind: gotcha
last_verified: 2026-12-07
---

# Steam's library hero image puts its characters right of centre; crop it from about 85% across

**One-liner:** a game's library hero (`library_hero.jpg`, 3840 × 1240) is composed for the Steam client, which lays the game's logo over the left side, so the characters and key art sit right of centre. Cropped centred into a narrower box (a 3:2 card), faces land on the card's right edge or are cut. `object-fit: cover; object-position: 85% 50%` brings them in.

*Playmoir desktop 2.0, Home's postcards, 2026-12-06/07; the founder: "move them to the left a bit", then "it does look better with that".*

Related: `object-position-percent-is-container-relative.md` (the same percentage crops differently in every box size, so check the crop at each card size you ship).
