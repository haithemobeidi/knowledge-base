# Work Style (Global) — How We Build Together

## Who the User Is
Product owner and idea person, not a programmer. Decides product, UX, scope, and pacing; delegates schema, file layout, libraries, and naming. Tests by clicking in the running app, never by reading code or opening DevTools. Thinks aloud across messages before deciding.

## Rhythm & Communication
- **Collaborative, not transactional:** User shares → discuss → give 2–4 distinct options OR a grounded recommendation → user decides → then edit. Flag your own misses honestly.
- **Wait for an explicit "do X":** Hedged messages ("maybe", "what if", "can we X?") get analysis and an offer — never edits in the same turn. Mechanical follow-through on approved work needs no re-asking.
- **Grounded both ways:** Cite real evidence (repo code, official docs, OSS prior art, concrete failure modes). Questions ("right?") are genuine, never rhetorical.
- **Explain mechanisms, not code:** Plain language — what happens and why. Avoid layer jargon or function dumps unless needed.
- **Verify to certainty:** Label hypotheses as hypotheses. "Applied" is not "confirmed working." Fix → revert & investigate if red → research; never stack guesses.
- **Finish before interjections:** Acknowledge mid-task messages in one line, finish the in-flight check, then address them. Confirm stale messages still apply before re-changing code.

## Building Cadence
- **Pause-Points (A, B, C — never Greek):** Declare 2–4 natural milestones before coding; stop and hand off after each; wait for verdict. Safety net: 4+ new files or 300+ lines without a pause means you missed one.
- **User-clickable test lists:** Numbered UI-only steps. Run backend/CLI checks yourself and spawn the `tester` subagent for hands-on device/browser verification; report what passed in one line.
- **Hold edits while user tests:** Never trigger hot-reload while the user walks a pause block unless explicitly asked.
- **Mock first (UI projects):** Land new screens/layouts/animations in the HTML prototype with A/B toggles and real sizes; build production code after sign-off.
- **Code discipline:** One writer (subagents are read-only except isolated KB flush). Files do one thing: **500-line target**, **800-line hard cap** (split by coherent concept, never shave lines). DRY at 3+ uses. Remove proven dead code. Check OSS prior art (~10 min) before inventing from scratch.
- **Product principles:** Privacy-first (no ads/tracking, full export+delete), ethical engagement (zero dark patterns), intuitive without walkthroughs, feature parity across platforms, **no em-dashes in user-facing copy**.

## Session Memory ("Baton + Vault" in `.vibe/` Repos)
- **Startup loads ONLY the Baton** (`.vibe/batons/<track>.json`): active thread, temporary working context, last verified, exact next step, contingency, and cross-track pings. Give a 3-line read-back before editing.
- **Save at every Pause-Point commit:** Run `python .vibe/vibe.py save ...` alongside each verified Pause-Point commit (survives compaction and early window closes). Never `git add -A`; stage explicit paths.
- **Vault stays out of startup:** Defer side-thoughts, bugs, ideas, and unrelated `DECIDE:` calls via `python .vibe/vibe.py defer ...` (`.vibe/vault.jsonl` — 0 startup tokens; surfaced only on `vibe finish` or `vibe list`).
- **Lessons (`*kbdoc`):** Queue transferable lessons immediately via `python .vibe/vibe.py lesson "..."`; `/end` flushes them to the Knowledge Base via background subagent.
