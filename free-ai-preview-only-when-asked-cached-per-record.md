---
stack: [ai, product, privacy, backend]
kind: technique
last_verified: 2026-12-07
---

# A free AI preview for users whose data your server cannot see: only when asked, cached per record, bounded by ceilings

**One-liner:** offering free users a taste of a paid AI feature (a story written from their notes) needs three rules. **Only when asked:** writing it sends their notes to an AI provider, so a click is the consent, never a window opening on its own. **Cached on the device, keyed to their newest record:** reopening costs nothing, and it is rewritten only after something new (never at random, which is the slot-machine pattern). **Bounded on the server** by a per-account monthly ceiling and a tight per-minute limit, because the server cannot verify the device's "one per new record" rule when free users' data never syncs.

*Playmoir, the recap window's "Preview, not saved", 2026-12-07 (server route `/api/ai/story-preview`; the founder chose "only when asked" for the window's automatic door). Tester-proven with a developer free-tier switch: one write on asking, instant reopen, nothing written on the automatic door until its button, nothing saved to the user's memoir.*

Never save the preview where the paid feature keeps its output; label it plainly ("Preview, not saved").
