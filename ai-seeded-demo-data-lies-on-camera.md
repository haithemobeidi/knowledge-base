---
stack: [ai, demo-data, marketing, screen-capture, llm]
kind: gotcha
last_verified: 2026-11-28
---

# AI-seeded demo data lies on camera: read every legible line before you film

**One-liner:** a demo seeder that asks a model to write plausible notes for real games will invent facts, and a camera shows every word. One seeder's notes for one game described a different, older game's characters and places; another game's entries invented regions. Before filming, read every legible line of the seeded data, then frame it out or replace it with verified notes. Check the AI tidy-up and "woven story" outputs the same way: even a label that looked invented ("Main Road") turned out to be real text from the store's own trophy list.

*Playmoir, social track, 2026-11-28. Found by reading the seeded app's text before recording demo videos.*

## What happened

- The seeder wrote the journal prose for "007 First Light" using names and places (Fetch, Curdun Cay, Seattle) that belong to inFAMOUS, a different game.
- Another game's entries invented regions that do not exist in it.
- A "Main Road" in one entry looked invented but came from Steam's own trophy text, so it was real. Not every suspicious line is wrong, and not every plausible line is right.

## Why it is worse on camera

The audience reads the data at video speed with no chance to question it, and the viewers are exactly the people who know the game. A wrong place name in a marketing video is a visible factual error attached to the product.

## The rules

1. **Read every legible line of seeded data before recording.** Notes, titles, tags, milestones, trophy names, recap text.
2. **Frame it out or replace it.** Crop it, keep the screen where the text is not readable, or replace the entry with verified notes (each claim checked against a source).
3. **Check AI post-processing too.** The "tidy-up" of a note and any story the app weaves from several entries can introduce or inherit errors, so read their outputs as well.
4. **Trace a suspicious line to its source** before keeping or cutting it.

## Related

- [llm-summarizer-canonicalizes-user-content.md](./llm-summarizer-canonicalizes-user-content.md): a different way an LLM rewrites content into something plausible.
- [local-fixture-reverts-under-authoritative-sync.md](./local-fixture-reverts-under-authoritative-sync.md): another trap in seeded demo data.
- [film-a-desktop-app-over-cdp-fake-mic-and-second-window.md](./film-a-desktop-app-over-cdp-fake-mic-and-second-window.md): filming the seeded app.
