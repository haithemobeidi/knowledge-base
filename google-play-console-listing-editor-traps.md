---
stack: [google-play, play-console, android, store-listing, assets]
kind: gotcha
last_verified: 2026-11-28
---

# Google Play Console listing edits (Nov 2026): the save flow's two gates, and the asset editor's silent traps

**One-liner:** saving a store listing asks for an AI asset declaration, and sending it for review without a trader status declaration stops at "1 issue found" until you press "Proceed anyway"; quick checks then run for up to 14 minutes. In the asset editor the hi-res icon must be an opaque full square (Play rounds the corners itself), an upload lands only in the slot whose picker you used, re-uploading a byte-identical file attaches nothing, slot order follows upload order, and the two tablet slots keep their own copies of old screenshots. Release notes stop at 500 characters per language.

*Playmoir Android and social tracks, 2026-11-10 and 2026-11-28, observed in the live Play Console while editing the listing and later rebranding it. These are the console's behaviours as seen then, not documented guarantees; the source for the AI label's scope is Google's help page (answer 17262077). The UI changes often.*

## The save flow

1. **AI asset declaration.** Every save asks "Don't label assets" or "Label assets as created or edited using AI". Google's help page scopes it to **visual assets**, and declared assets carry an AI label on Play. Answer for what the screenshots, icon and graphics really are.
2. **Trader status gate.** Sending changes for review with no trader status declared shows **"1 issue found"** and a "Proceed anyway" button, which opens a reasons checklist and an acknowledgement; after it, "Submit N changes for review" unlocks. Declaring the status first avoids the detour.
3. **"Running quick checks"** then runs, for up to **14 minutes**.

## The asset editor

- **The hi-res icon is an opaque, full square.** Play masks the corners itself (at 20%) and adds the shadow. Render it from the vector master **without** the master's rounded tile, or the corners are rounded twice.
- **An upload from one slot's picker lands in that slot only.**
- **Re-uploading a byte-identical file** the library already holds silently attaches nothing. Pick it from the library and choose "Add".
- **Slot order follows upload order, not file names.** Check the order after uploading, and drag.
- **The 7-inch and 10-inch tablet slots keep their own copies** of old screenshots. A rebrand clears three sets (phone and both tablets), not one.
- **The promo video URL** is part of the listing too; check it in a rebrand.
- **Release notes are capped at 500 characters per language**, counting bullets and line breaks. Draft them against the limit before opening the editor.

## Where the numbers moved

The listing funnel (visitors, unique install clicks, and the click-through rate that replaced "conversion rate" in mid-2026) lives on **Grow users > Store listings**. The old Store analysis page only points there.

## Driving it with an agent

- Items in the **collapsed** side rail do not respond to a ref click: open the rail first.
- After any listing change, walk every slot and read its order back, rather than trusting that an upload "went through".

## Related

- [rebrand-audit-covers-every-raster-that-shows-the-app.md](./rebrand-audit-covers-every-raster-that-shows-the-app.md): the store screenshots and promo video are part of a rebrand audit.
- [play-billing-sideload-testing.md](./play-billing-sideload-testing.md)
- [claude-in-chrome-traps.md](./claude-in-chrome-traps.md): driving the console from the user's Chrome.
- [verify-the-artifact-your-user-receives.md](./verify-the-artifact-your-user-receives.md)
