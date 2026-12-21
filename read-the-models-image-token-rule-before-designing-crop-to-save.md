---
stack: [gemini, llm, vision, cost]
kind: gotcha
last_verified: 2026-12-21
---

# Read the model's image-token rule before designing "crop the screenshot to save money": Gemini 3 budgets tokens per picture by a level, with no per-pixel formula

**One-liner:** Gemini 3 sets image cost by a `media_resolution` level, a maximum of about 280 (low), 560 (medium), 1,120 (high, and the default) or 2,240 (ultra high) tokens per image, and its page gives no formula by width and height. So the dials that are certain are how many pictures are sent and at which level; what a crop saves is not stated and has to be measured. Four crops sent as four images are budgeted as four pictures, not as one.

*Playmoir, 2026-12-20 and 12-21: the founder proposed letting a player select regions of a game's screen (the health bar, the stats) so the AI reads only those, "to make the AI cheaper". The figures are from the raw text of Google's media-resolution page, read 2026-12-21. Not run: no image was sent and no usage figure was read back, and the price per token came from a note in the project's own code, not from the price page.*

## The trap inside the trap

The first answer given was "Gemini bills a flat count per picture whatever its size, so cropping saves nothing". That came from a search tool's summary of the page. The page itself says the setting fixes "the maximum number of tokens allocated" and calls the table's figures "approximate". A ceiling is not a flat price: a small image may or may not come in under it, and the page does not say. The summary dropped two words and turned an open question into a fact. See [fetched-quotes-can-be-invented-grep-the-raw-page.md](./fetched-quotes-can-be-invented-grep-the-raw-page.md): fetch the raw page and grep it before a number goes into a design or a doc.

## The mechanism, as far as the page states it

- The level is a request setting (per request, and on Gemini 3 per image). It caps the tokens for each image.
- So the cost of looking at pictures is at most `images sent x the level's figure`. At $0.50 per million input tokens, one image at the default is at most about $0.0006, and a frame a minute through a two-hour session (120 images) is up to about $0.07, more than twenty times a text-only summary of the same session.
- A crop's certain gains are accuracy (small text fills the frame) and privacy (the chat, a friend's name and a notification stay out of what leaves the machine). Its saving in tokens is unknown until measured.
- This is one vendor's rule for one model family. Other models bill by image size, and there a crop does save. The rule is per model: read it, never assume it from the last model used.

## What to do

- **Read the image-token rule first**, on the raw page, for the model the feature will ship on, and write the arithmetic down before any design work.
- **Measure before believing a saving:** send one whole frame and one crop at the same level and read the usage figures each response reports.
- **The levers that do not depend on that measurement, largest first:**
  1. Send fewer pictures: choose the moments (a key the user presses, an event the app already knows about) over a fixed timer.
  2. Read on the device and send text: a local text reader over the frame costs nothing per use and sends a few dozen text tokens.
  3. Lower the level for images that stay legible at it (a tight crop of large text may read fine at low, a quarter of the default's ceiling).
  4. If several regions must go, put them in one image, not one image each. Untested here: whether small text on such a sheet stays readable at a low level.

## Related

- [gemini-3-flash-preview-thinks-high-by-default.md](./gemini-3-flash-preview-thinks-high-by-default.md)
- [fetched-quotes-can-be-invented-grep-the-raw-page.md](./fetched-quotes-can-be-invented-grep-the-raw-page.md)
- [byo-api-key-client-direct-tier.md](./byo-api-key-client-direct-tier.md)
