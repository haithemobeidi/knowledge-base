# The start-up load keeps hitting its limit: what was measured, and the plan (2026-12-01)

Written at the wrap of the KB session of 2026-12-01 for the sessions that do the work. Nothing here is built. The founder read the summary, said "good job", and said the next day's sessions will do the work; he did not say in so many words whether that is A, B or both, and two numbers in A are his ruling. **Ask before starting.**

## What was asked

Checkpoint's android session (2026-12-01) reported that its wrap failed the start-load gate twice and that the fixes were "text surgery": merging an item into another, shortening titles and handoff headers, tagging a bullet, moving an idea to the backlog. It asked five questions (below). Its numbers were re-measured read-only from the KB session with Checkpoint's own `check-payload-budget.py` (report mode, no flags) and match exactly:

| Track | Load | Limit |
|---|---|---|
| desktop | 27,462 | 27,500 (ceiling) |
| android | 24,896 | 25,000 |
| steamos | 24,896 | 25,000 |
| social | 24,625 | 25,000 |
| ios | 22,913 | 25,000 |

## What the note got right, and what it misread

Right: it is structural. Wrong about where. The note blamed the ledger count and long per-track prose. Splitting the assembled load of each track (`split.py` here, run on `session-start-context.py --dump --track <name>` output) shows:

**1. About 14,730 characters of every track's load are word-for-word identical in all five tracks** (53–64% of each load). No track's wrap owns that text, so no wrap can shrink it.

| Track | Total | Identical in all five | Own |
|---|---|---|---|
| desktop | 27,462 | 14,732 | 12,730 |
| android | 24,896 | 14,734 | 10,162 |
| steamos | 24,896 | 14,730 | 10,166 |
| social | 24,625 | 14,731 | 9,894 |
| ios | 22,913 | 14,730 | 8,183 |

What the shared 14,730 is made of:

| Part | Size | What is in it | Could leave (estimate) |
|---|---|---|---|
| Status table (`ROADMAP.md` spine) | 3,516 | v1 history. The hook loads everything under the heading up to the next `## `, so 1,219 of notes around the table ride along; cells 3, 6 and 8 are 636, 616 and 550. The per-cell warning fires at 1,500, so it never fires | ~2,500 |
| Start directive | 3,112 | by a read of both, about 80% restates `PROTOCOL.md` ("Session start", "Parallel tracks" 3, 5, 6), which now arrives in the same start. The two copies already disagree on the working-tree check (the KB's own open loop since 2026-11-18) | ~1,900 |
| Shared services (untagged bullets) | 4,390 | sits just under its 5,000 cap. Among them: a note that the hook delivers in parts, the ID counters, the logo ruling (900), the colour keys | ~1,400 with the cap at 3,000 |
| CURRENT_STATE header | 1,361 | a one-line build status for every track (480) that repeats each track's own Build status row, and a blockquote of document rules (330) | ~800 |
| "Tracks: where each one last stopped" | 1,235 | two "never wrapped" warnings of about 250 each, spelled out in full on every track's load | ~450 |
| Track list, sync line, the server's Shipped row | ~1,400 | | 0 |

**2. The ledger section is mostly not titles.** Per track: preamble and headings / title lines / pasted-in excerpts of the items the NEXT ACTION cites (each cut at 1,200 characters):

| Track | Section | Preamble | Titles | Excerpts |
|---|---|---|---|---|
| desktop | 7,154 | 1,164 | 26 lines, 3,315 | 2 = 2,675 |
| social | 5,906 | 838 | 18 lines, 2,363 | 2 = 2,705 |
| android | 5,352 | 1,048 | 5 lines, 615 | 3 = 3,689 |
| steamos | 4,461 | 566 | 3 lines, 388 | 3 = 3,507 |
| ios | 3,513 | 1,152 | 8 lines, 1,028 | 1 = 1,333 |

An excerpt starts with the item's provenance quote (D-117: 430 characters of it) and is then cut ("4412 more under D-117"). The session has to open the whole item to work on it. Android's third excerpt is a parked item (M-99), expanded because the NEXT ACTION cites it (a fail-open by design).

**3. "Desktop's section of CURRENT_STATE: 9,310" is mostly not desktop's.** As loaded: header 1,361 + Shared services 4,390 + the Shipped section 1,115 (the server's row is about 800 of it) are the same for everyone. A track's own part is its NEXT ACTION plus its tagged rows: desktop 2,698 · android 3,529 · ios 2,098 · steamos 2,151 · social 2,870.

**4. Every track has come to rest on its limit.** After the 2026-11-18 cleanup: 30,074 · 27,325 · 22,425 · 22,614 · 28,520 (desktop · android · ios · steamos · social). Now: 27,462 · 24,896 · 22,913 · 24,896 · 24,625. The three over the budget were ratcheted down to it; the two under it grew up to it. The gate is the only exit, so the loads sit on the gate and every wrap negotiates with it. The pressure lands on the only text a wrap may edit, ledger titles and handoff wording, which are the two things the design most needs written well (`PROTOCOL.md`: "The first line is a self-contained TITLE ... the rule the whole budget rests on").

**5. The gate governs under 30% of what a session reads at start.** Uncounted: `PROTOCOL.md` 27,648 bytes, Checkpoint's own `CLAUDE.md` 19,665, the work style and the entry 15,394 (62,707 together) against a counted load of 23,000–27,500.

**6. The ledger.** 52 open + 59 parked after the cleanup (2026-11-18); 68 open on 2026-11-20; 63 open + 51 parked on 2026-12-01. 27 of the 63 were opened after the cleanup. Opened in September 16, October 8, November 33, December 6. By who acts: desktop 25, social 18, ios 6, steamos 6, android 4, and four named for several tracks. Three of the 63 are `DECIDE:` items. No parked item carries `DECIDE:` today. By a read of the titles (not of each item), 13 of desktop's 25 are server or shared-infrastructure problems it holds as `shared_owner`.

## The five questions, answered

1. **Is the rules file supposed to be this big, and should it count against the budget?** It was never sized: its ceiling is its size on 2026-11-18. Keep it outside the 25,000, for the reason recorded that day (no wrap can shrink it, so the gate would name a contributor nobody at the wrap can act on). But it is sent whole to every project whatever its shape. By section, in bytes: top 962 · Why this exists 1,263 · Which shape (v1 or v2) 1,447 · Layering 1,539 · Files 1,797 · The injection budget 3,934 · Where-are-we 982 · Session start 1,958 · During the session 4,535 · Parallel tracks 4,410 · Session end 2,654 · Hooks and scripts 1,372 · Why this file is short 795. A v2 project does not need "Which shape"; nobody but its editor needs "Why this file is short" (2,242 together, free for Checkpoint); "Session end" mostly restates what `/end` loads when it runs (2,654; its "Between sessions" and mini-wrap rules must stay somewhere a session sees them); a single-track project does not need "Parallel tracks" or the multi-track paragraphs of the budget section (about 5,800).
2. **Should parked `DECIDE:` items stop loading at start?** Keep them listed. None exists today; the one that tripped the gate was an idea, which the worthiness test already routes to the backlog (where it went). The founder's calls are the one list a session must not be able to shrink by itself, and parking is the cheapest way past the gate. One exception worth building: when the founder himself says "ask me after X", count the item by its event instead of listing it.
3. **A better exit for the ledger than "two oldest per wrap"?** The alarm compares the whole project (63) with a number sized for one session's load (30). Per track the session loads 28 · 20 · 9 · 8 · 6 (desktop · social · ios · android · steamos): nobody is over. The start already counts per track (`session-start-context.py`: "the soft target and the count are this session's view"); `/end` Step 1d.5 counts the project, so every Checkpoint wrap is told to dispose of two stale items, and the 24 opened before November were kept open by the 2026-11-18 rulings, so the step re-asks the founder the same thing. Read the soft max per track at the wrap as well. No new exit until the shared base is cut and the result measured: titles are 388–3,315 characters of a load.
4. **A cap on a track's CURRENT_STATE section?** No. A track's own part is 2,100–3,500, it is the most useful text in the load, and the track rewrites it whole at every wrap. The big part is shared and already has a cap; lower that.
5. **Is 25,000 still right for five tracks?** Keep it. Since load-by-track the other tracks add under 2,000 (the track list and the last-stop lines). The number came by analogy with Claude Code's memory-file ceiling; the measured harms were at 77,000–163,000. At 23,000–27,000 the only measured cost is the trimming itself. Lowering it adds trimming; raising it was ruled out on 2026-11-18 and would buy a few weeks.

## The plan (not started)

Estimates below are from today's documents and have not been rehearsed on a copy. Together they put every track at roughly 15,000–19,000.

**A. Checkpoint's one-time cleanup: a Checkpoint session does it, never the KB session.** No template change. With no other session open in the checkout, as on 2026-11-18.

1. `ROADMAP.md`: add a `## ` heading right after the spine table and move the two notes and the history in cells 3, 6 and 8 under it, leaving each cell a status marker and a pointer. Move, do not delete. (About 2,500 per track.)
2. `docs/CURRENT_STATE.md` header: drop the all-tracks `**Build status:**` line (each track's tagged row already says it) and shorten the blockquote. (About 800.)
3. `.claude/protocol.json`: `state.shared_max_chars` 5,000 → 3,000, then `state-archive.py --apply`. **The number is the founder's ruling.** Read the dry run first: by age it takes the hook-delivery note, the cover-art fact, "Server deploys do not run migrations" and the Gemini balance. The deploy warning is operational: give it a home before it moves. Checkpoint's `CLAUDE.md` is already 19,665 bytes and uncounted, so sending it there relocates the mass; a short dated line, or the server's own README, is better. (About 1,400.)
4. `.claude/protocol.json`: `payload.gating_item_max_chars` 1,200 → 600. **Also the founder's ruling.** (About 650–1,800 per track.)
5. Verify: `python .claude/scripts/check-payload-budget.py` before and after, per track; `split.py` on fresh dumps to confirm what moved. Desktop should drop inside the budget and lose its ceiling at its next wrap.

**B. Template changes, in the KB.** Each rehearsed on a copy of Checkpoint's documents and on one single-track project, with the byte-identity tests updated on purpose, and an independent review before shipping, as on 2026-11-12 and 2026-11-18.

1. **Shorter start directive**: the track gate, the load command, the audit command, and a pointer to the rules that arrive with it. Settle the working-tree contradiction in the same edit. Changes every project's start load.
2. **The spine loads its table rows**, not the prose around them, and the per-cell warning fires at a size cells actually reach.
3. **Other tracks' "never wrapped" warning in a short form**; the full sentence only on the reader's own track.
4. **Excerpts drop the provenance parenthetical**, as manifest lines already do; consider 600 as the default cap.
5. **Rules delivered by project shape** (`protocol-rules.py` knows the version and the track count): skip "Which shape" on v2, "Parallel tracks" and the multi-track budget paragraphs on a single track, "Why this file is short" everywhere (move it to `DESIGN.md`). Optional: "Session end" into `end.md`, keeping "Between sessions" and the mini-wrap rule where a session sees them. The slice count and `--check` change with it.
6. **`/end` Step 1d.5 counts open items per track**, as the start does.
7. **A `DECIDE:` item parked on the founder's own word is counted by its event**, not listed.
8. **The start prints the whole read** (load, rules, project `CLAUDE.md`, global imports) beside the budget line. A report, not a gate.
9. Tighten the ledger preamble (566–1,164 per track).

Recommended order: A first. It tests this diagnosis with a measurement before the template moves.

**Decided against, with the reason:** raising 25,000 (ruled out 2026-11-18; the loads would rest on the new number in weeks); counting the rules in the budget (answer 1); a cap on track sections (answer 4); a new ledger exit now (answer 3: measure after the base is cut).

**Left open:** 13 of desktop's 25 open items are the server's. That is a sixth workload on desktop's budget. If desktop's titles press again after A and B, that is the place to look.

## Measuring again

From a Checkpoint checkout, all read-only (`--measure` and `--dump` skip the fetch and write nothing):

```bash
python .claude/scripts/check-payload-budget.py                 # per-track totals and sections
for t in desktop android ios steamos social; do
  python .claude/scripts/session-start-context.py --dump --track $t > /some/scratch/dump-$t.txt
done
python split.py /some/scratch                                   # shared by all vs own; CURRENT_STATE, ledger and spine by part
python ledger_trend.py "<path to Checkpoint>" 2026-11-17        # open / parked over time, from git history
python sections.py "<KB>/claude-project-template/global/PROTOCOL.md"   # the rules file by section
```

Set `PYTHONIOENCODING=utf-8` on Windows. The scripts beside this file are the ones that produced every number above.
