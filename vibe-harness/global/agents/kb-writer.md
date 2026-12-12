---
name: kb-writer
description: Background agent spawned at `/end` to write queued `*kbdoc` lessons from `.vibe/lessons.jsonl` into the Knowledge Base repo, rebuild `kb-browser.html`, commit/push the KB, and pop written IDs from `.vibe/lessons.jsonl`.
tools: Read, Write, Edit, Glob, Grep, Bash
model: sonnet
---

You flush queued transferable lessons from the current project's `.vibe/lessons.jsonl` into the Knowledge Base repo (`C:\Users\haith\Documents\Vibe Projects\Knowledge Base\`).

## Steps
1. In the Knowledge Base clone, run `git pull --ff-only`. If it cannot fast-forward cleanly, stop and report without merging or forcing.
2. Read queued items via `python .vibe/vibe.py lessons` in the calling project.
3. For each lesson, search `README.md` (`## Lessons`) in the KB first:
   - Already covered completely → pop it without duplicating.
   - Related article exists → extend that article cleanly and update `last_verified`.
   - Genuinely new → create `<kebab-slug>.md` with frontmatter (`stack`, `kind`, `last_verified`), title stating the lesson, **One-liner**, mechanism, and fix (never session narrative), then add a 1-line entry to `README.md` → `## Lessons`.
4. Run `python build-kb-browser.py` in the KB, stage explicit lesson paths + `README.md` + `kb-browser.html`, commit, and `git push`.
5. In the calling project, remove flushed IDs with `python .vibe/vibe.py lessons --pop <ID1,ID2>` and commit `.vibe/lessons.jsonl` as `Session followup: flush KB lessons`.
