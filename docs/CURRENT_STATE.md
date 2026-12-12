# Knowledge Base — Current State

_Last updated: 2026-12-12_

> **Deliberately minimal.** This repo is a reference library and the home of the
> project template, not an app — so it carries two documents and no machinery:
> this file and `HANDOFF_LOG.md`. No hooks, no ledger, no scripts, no `/start`.
> Nothing auto-loads them; a session working on this repo reads them first.
>
> They exist because multi-session work happens here — a template change, a
> mining pass, a site rebuild — and until now that work lived entirely in one
> session's context. A session that ended mid-build left nothing behind. That is
> the exact failure the template's protocol exists to prevent, and this repo did
> not have it.
>
> Keep this file to the state of the **repo**: what the template is at, what is
> rolled out where, what is in flight. Session narrative goes in the handoff log.

---

## 📍 NEXT ACTION

**THE CROSS-PROJECT BOARD (Checkpoint D-125): THE MOCK CARRIES THE FOUNDER'S THREE PICKS AND LIVES IN THE KB FOLDER (2026-12-12, second session); NEXT ARE HIS CALLS ON WRITE-BACK, THEN THE ACTION MOCK (PAUSE B).** Open `board.html` at the Knowledge Base root (rebuild: `python vibe-harness/dashboard/build.py`). Code in `vibe-harness/dashboard/` (`snapshot.py` reads every project read-only: a harness project's Vault and batons, a protocol project through the move's own parser run dry, the KB's own NEXT ACTION; `build.py` inlines `page/*` into one file). **Where the page lives (his call 4, decided):** "make sure you move the board to the kb folder too". The page holds every project's real items and the KB is public, so `/board.html` is in `.gitignore` and `build.py` refuses to write the page inside a repository at any path git does not ignore (a tracked file counts as not ignored); `tests/test_board_build.py` holds the four cases. The old `C:\Users\haith\.vibe\board.html` is a pointer to the new place. The page is a snapshot: the build bakes a copy of what it read into the file (he asked "doesn't the board pull from the projects?": it reads their own files, nothing was restructured, but a page opened from disk cannot read them itself). **His three picks (call 1, decided and built into the mock; the losing halves and their toggles are deleted):** layout "focus works but i should be able to collapse any column, i like that" (every column folds to a rail that keeps its name and count; Parked and Later start folded; the choice is remembered in the browser); details "do expand, not side panel" (the card grows into a sheet; the side panel is gone); motion "glide is fine" (the cascade is gone). The mock panel keeps slow motion, the reduced-motion preview and replay. Proven by the tester agent in headless Edge on a fresh profile (12 items, then 7 on a recheck at the new location: folds and widths, counts against the embedded data, the fold surviving a reload, Enter and Space toggling a column with focus kept, a card in a folded column opening at full size, the old address forwarding; no console messages); how it looks and feels is his to judge. First look, the founder (2026-12-12): "looks good ... i see bugs i didn't know existed so it's already doing the job. as long as i can browse by project and by category within project, i should be good" (the rail's project cards, then Kind and track chips, do that). **Still his to call:** (2) keep the bridge for projects not yet moved (recommended: same parser as the move, so a project reads the same before and after; ledger projects mark no bugs until they move) or show only moved projects; (3) "active" = a commit in the last 30 days (6 shown, 9 behind "+9 quiet"). **WRITE-BACK IS A REQUIREMENT (the founder, 2026-12-12): "i need to be able to set statuses/ change stuff within the board"; "it shouldn't just be read only, i want some ability to take action, mark something as already fixed, as priority and it will be incorporated into the session next time ... so maybe i pick D-110 but I also want to fix a bug, I can prioritize for next session", then "just some ideas".** Designed with him before any code; the options were put to him 2026-12-12 (second session) and wait on his answer. Grounding gathered that session: every comparable tool found uses a small local helper bound to the machine itself, and none commits by default (Backlog.md's `autoCommit` is `false`, read from its raw ADVANCED-CONFIG.md; Kandown, faru and vibe-kanban reported by a research pass, not re-read); a full read of all 15 projects takes about one second, so a helper can re-read on every page load; only a moved project can be acted on (today Checkpoint, 116 of 213 items), which is a reason to move the others rather than write into v2 markdown. The three places a click can land: **(A) straight into the project's record through its own `vibe` command, left uncommitted for that project's next wrap** (what Backlog.md does; risks: the change sits uncommitted on a quiet project, and `sync_line` stops a start that is behind origin with a dirty tree; the rules card's "own hunks only" needs a sentence for the board's lines); **(B) an outbox beside the project, outside its git files, that the project's next start (and wrap) applies mechanically, reports and commits with its own work; the board shows the card as pending until then, and an unapplied request can be undone without a trace** (recommended: nothing changes in a checkout outside a session; risks: the record changes only when a session starts there, and the outbox is per machine); **(C) straight in and committed by the helper** (reaches the other machine at once; risks from the KB's own lessons: `git-commit-pathspec-takes-the-working-tree.md`, `release-gate-keyed-to-a-commit-breaks-in-a-shared-checkout.md`). Whichever lands: the helper is loopback only with a per-launch token and a Host check, takes a project name from the snapshot and an exact verb, never a path or free text (`tauri-desktop-security-hardening.md`); the Vault's read-all, write-all needs a lock once a second writer exists (`claim-before-the-first-await.md`: `cmd_mutate_vault` and `cmd_defer` have none today); the card repaints from the re-read row, and "pending" is derived from the request itself (`guarded-write-through-an-apps-own-form.md`, `derive-dont-track-ui-flags.md`). **Pick for next session:** a per-track list the track's next start shows first, above its baton's next step, in the shape `blockers` already has (IDs on the baton, titles at start, dropped when the item is done); new commands `vibe pick <ID>` / `unpick`. Open with him: a pick lasts until done or unpicked (recommended) or for one session; first actions are mark fixed, pick, change kind (recommended), with park and unpark after; the live board opens from a launcher in the KB folder (recommended) or starts with Windows. **Pause B (next):** the actions in the mock, faked, signed off by him (buttons on the sheet, the pending state, the pick strip, undo). **Pause C:** the harness side (pick list at start, the chosen landing, the lock) with tests, then the helper and the real buttons, tester-proven on Checkpoint; drop `mock.js`, persist each project's colour (now the three busiest get blue, orange, aqua; the dataviz validator allows no more than three side by side; the rest a neutral dot, every card names its project). **Pause D:** docs, Checkpoint takes the harness update and removes `scripts/generate-board.mjs` in its own session, D-125 closes with a `vibe note` from a Checkpoint session (never written from here).

**vibe-harness is merged with the protocol and live on Checkpoint (2026-12-12, Checkpoint D-124, nothing cut).** Gemini's 2026-12-03 build (baseline `c3b07a8`) plus Pause A `9915b49` (the migration keeps every word: items verbatim, the newest handoff whole, APP_STATE, per-track watermarks, merged settings, the count line, If-it-fails and Confirm required), Pause B `0d5389f` (a 2,883-char rules card replaces the 27,600-char PROTOCOL.md in a harness repo; per-track rules docs; one writer; the template's PROTOCOL_ENTRY and global /start, /end recognise `.vibe/`), `3957bcb` (`vibe kind`), `636e21b` (`vibe note`, the archive skipped by the checks). A fresh Checkpoint session: 45.1k tokens before the first message (was 61.8k), the desktop start 2,389 + 2,947 + 4,857 chars (was 32,456 + 20,185). How to move another project: `vibe-harness/README.md` → "Moving a project over"; each in its own session, every session in that checkout closed. The global work style is unchanged (rewritten without cutting words it saved 353 bytes).

*(Superseded background — 2026-12-01 start-load measurement, kept for reference in `docs/start-load-2026-12-01/FINDINGS.md`)* — Checkpoint's android session reported its wrap failing the start-load gate twice and fixing it by trimming text. Measured read-only from here: every track rests on its limit (27,462 · 24,896 · 22,913 · 24,896 · 24,625), and about 14,730 characters of each load are identical in all five tracks, owned by no wrap (the status table 3,516, the start directive 3,112, the shared facts 4,390, the header 1,361, the last-stop lines 1,235). The plan has two halves: **A**, Checkpoint's one-time cleanup, done by a Checkpoint session and never from here (the status table's history moved below it, the header's build line, the shared cap 5,000 → 3,000, the excerpt length 1,200 → 600; the two numbers are the founder's ruling); **B**, template changes here, rehearsed on a copy of Checkpoint's documents first (a shorter directive, the spine as table rows, short warnings for other tracks, excerpts without provenance, rules delivered by project shape, the wrap's open count per track, founder-deferred calls counted by event). Recommended order: A first, because it tests the diagnosis with a measurement. The founder read the summary and said the next day's sessions will do the work ("i'll make note for tomorrows sessions to do the work for today"); he did not name A, B or both. **Ask which before starting, and get the two numbers ruled.** Not approved, as before: raising any budget or ceiling.

*(Superseded 2026-12-12: projects now move to vibe-harness instead; kept for its history.)* **Then, standing since 2026-11-29: sync the other protocol projects to the current template, each in its own session ("integrate the protocol"). Checkpoint is done (and since seen live: its android session reported the rules arriving in four parts at every start, 2026-12-01; its `settings.json` wires `protocol-rules.py` four times): synced 2026-11-29 (its `2c96fdc1`; `protocol-rules.py --check` OK); its next fresh session should show "Session protocol rules — part 1 of 4".** The change (template `4d92729`, state `15e0758`, the 2026-11-19 wrap) was pushed 2026-11-29 on the founder's word ("commit/push the KB that's it"). Until a project is synced its sessions get `PROTOCOL.md` only if they read it by hand: Checkpoint's `settings.json` has no `protocol-rules.py` entry and the script is missing (found by Checkpoint's steamos session, 2026-11-29, `check-template-drift.py`: 5 of 19 managed files differ). Also 2026-11-29: every `/end` now writes its track's queued lessons into the KB and pushes it, no asking (`end.md` Step 4c; the founder: "just write the KBs at the end of end and then commit/push the KB that's it ... it doesn't need permissions"), and the `kb` agent ships in `global/agents/`. Before that: Since 2026-11-18 `PROTOCOL.md` reaches only protocol projects, through their start hook (`protocol-rules.py`), and the global install imports the work style and `PROTOCOL_ENTRY.md`, with the spaces in their paths escaped. That was the first install whose imports load on this desktop: from 2026-09-08 they loaded nothing (MIGRATION.md §6f). Asked with it: keep the work style loading in every session here (recommended: it is what the global layer was built for; rerunning the previous installer undoes it, and on this desktop that brings back import lines that load nothing). After that, the user's pick. Checkpoint's 2026-11-18 cleanup is done and live: its `01651cb5` (the founder's rulings: `shared_owner` desktop, the dispositions as proposed, the webhook-secret warning moved into its CLAUDE.md first) and its first wrap on the new `/end` (`e38bb8e1`) passed all three of §6e's checks. Candidates: BuddySystem integrates the protocol in its own session (the user says "integrate the protocol" there — never from here), where `ledger-archive.py --retag` (built 2026-11-18, `049d2d4`) hands its seven `→all` items to the tracks that act; (the `PROTOCOL.md` trim and the `ledger-archive.py` split are done, `6903716`).

## Template rollout

The template is the KB's real deliverable. This table is what "where do we stand" means here.

| Project | Protocol | Synced to template | Notes |
|---|---|---|---|
| `claude-project-template` | **v2**; load by track, the `/end` budget gate and the lessons queue since 2026-11-12 (`23dc02b`); shared-state exit, one owner per item, parked items since 2026-11-18, plus `file_caps.twin_exempt`, `ledger-archive.py --retag` (its in-place half now `ledger_items.py`) and a `PROTOCOL.md` cut to 28,796 bytes the same day; later that day the rules leave `~/.claude/CLAUDE.md` for each protocol project's start hook (`protocol-rules.py`, §6f) and the global imports escape spaces | — | canonical |
| Playmoir / Checkpoint | **vibe-harness** (moved 2026-12-12, its `42765e69`; Checkpoint D-124) | n/a: the harness engine is copied in by `install.py --project` | five tracks; the v2 docs and scripts whole in its `docs/archive-v2/`. Before: **v2** (migrated 2026-09-22) |
| BuddySystem | **v2** (bootstrapped 2026-10-02) | behind — still on the pre-2026-10-20 single hook wiring | 3 tracks; inside budget on a copy (≤42%). Its CURRENT_STATE is 2,356 chars of tables, so the 2026-11-18 shared cap has nothing to do there; 7 of its 10 open items are `→all` (only new ones are stopped) |
| Cove, Cove-ACS-Expert, Zendesk-Copilot, armada-astra2, final-fantasy-resonance-ultrawide | v2, single track | behind the 2026-11-12 template | start payload unchanged by it and by 2026-11-18 (verified byte-identical on Cove, Zendesk-Copilot, armada-astra2, Tagsmith, Interview-Prep); they gain the gate + lessons queue + parking |
| Interview-Prep, Stash, Texsmith, Nuveen-Reporting, Tagsmith, armada-odin3 | v1, single track | behind (the last three also predate the 2026-10-20 parts wiring) | same: nothing about their start changes |
| TrainerKit, CLI-LLM-Hub, D4-Optimizer, MPV-Cinema, namesmith | pre-layering (own root PROTOCOL.md) | never installed | migration per `MIGRATION.md` §1–6 |

How any of them catches up: in that project's own session the user says **"integrate the protocol"** (`PROTOCOL.md`, top) — the agent pulls the KB, reruns the install script, syncs, adopts, commits. What runs per machine vs per project: template `README.md` → "Rolling out a template change".

**Other machines after the 2026-12-12 move** (the ARM laptop, the Linux laptop, the Mac): follow `vibe-harness/README.md` → "Setting up another machine", numbered steps with the exact commands and lines.

**Machines:** global layer installed and current on this Windows desktop
(`install-global.py` rerun 2026-11-18, the first run here whose imports load:
the clone path has spaces, and the unescaped import lines written since
2026-09-08 loaded nothing — measured, `install-global.py` docstring). The ARM laptop has never run
`install-global.py` (Checkpoint ledger D-1, open since 2026-09-09); the Linux
laptop's state is unknown. Both need `git pull` **and** `install-global.py`
— until then their `/start` and `/end` are the old copies, which still work
(the rules are written so older scripts and commands keep their behaviour).

## Protocol v2 — what is built

Built and committed in `70dc989` (2026-09-21): the payload budget and its guard, the
ledger manifest, the struck-ID guard, the three v2 document shapes, the I-PASS
handoff format, the ACCEPT step. Reasoning and sources are in
`claude-project-template/DESIGN.md`. **v2 is inert until a project opts in**
(`protocol_version` defaults to 1).

**Delivery in parts (2026-10-20, `b956737`).** Claude Code caps one hook string at
10,000 characters and swaps anything longer for a 2,000-character preview plus a
file path it never asks the model to read — so for a month every Checkpoint
session start received the preview, not the payload. The start hook now packs
the payload into labelled parts under `payload.part_chars` (9,000); `settings.json`
wires it 8× (`--part 1..8`) plus a `compact` entry (`--slim`). Part 1 builds,
prints the payload size and caches per session; the rest wait for the cache and
emit their slice. With it: manifest lines render `ID →tag (date) TITLE`; gating is
per NEXT ACTION section with capped expansions; `check-payload-budget.py` reports
delivery and fails on UNDELIVERABLE; the index hook skips binaries; a track may
declare its own `check_command`. `PROTOCOL.md` #9, `DESIGN.md` "Found after
shipping", `MIGRATION.md` §6c record it; lesson
`hook-output-string-cap-measure-what-arrives.md`.

**Load by track, the budget gate, the lessons queue (2026-11-12, `23dc02b`).**
Answers Checkpoint's D-106 ("fix it for good"). A v2 project with two or more
tracks gets a ~5,000-character core from the hook and each session loads its own
track with `session-start-context.py --track <name>`; single-track and v1 output
is byte-identical to before. `/end` Step 3b is a gate
(`check-payload-budget.py --strict --ratchet`); a project already over budget
gets a per-track ceiling once, at adoption, and it only moves down. Unwritten
lessons go to `docs/LESSONS_QUEUE.md`, not the ledger; titles starting `DECIDE:`
are listed first as the user's calls. `check-template-drift.py --sync` does the
adoption (`--adopt` alone for the first hop). `PROTOCOL.md` #10 and "Integrate
the protocol", `DESIGN.md` "Found after shipping … (2026-11-12)", `MIGRATION.md`
§6d, template `README.md` "Rolling out a template change".

**Shared state with an exit, one owner, parked items (2026-11-18).** Answers
Checkpoint's D-106 second round: the ceilings held, nothing shrank. A
CURRENT_STATE bullet tagged `- →<track>` loads only for that track; the
untagged shared bullets are capped (`state.shared_max_chars`, 5,000) and
`state-archive.py` moves the oldest to `docs/CURRENT_STATE_ARCHIVE.md`;
`shared_owner` in protocol.json; ledger `[~]` parked items counted by the event
they wait on (`ledger-archive.py --park/--unpark/--parked`); the gate
(`--track <name>`) stops on a shared block over its cap, a new `→all` item from
the wrapping track, or a parked item with no event. One parser for all three
readers (`protocol_config.state_segments`). A sync now adds any script the
template gained in one run. Same day: `file_caps.twin_exempt`, for names a
project repeats by design (Checkpoint SO-14). `PROTOCOL.md` #11, `DESIGN.md` "Found after
shipping … (2026-11-18)", `MIGRATION.md` §6e.

## Open loops

- **Checkpoint's Vault still carries the move's stamped dates (its 116 items all read "changed 2026-12-12").** The harness bug behind it is fixed (2026-12-12, the session after the mock): `migrate_v2.last_changed` gives an imported item its newest dated progress line, else the day it was opened, never the day the move ran; promise 9 in `tests/test_lossless_migration.py`, proven to fail on the old code. On the live projects the not-yet-moved ones now read their real days (Cove: 14 distinct days over 37 items). What is left is a one-time repair of Checkpoint's `.vibe/vault.jsonl` (each `updated_at` recomputed from its own body with that function), a Checkpoint session's call, never done from here; the board ages and sorts by creation meanwhile. Lesson: `an-import-that-stamps-updated-at-makes-every-item-look-new.md`.

- **Proven live 2026-11-18 on Checkpoint:** the shared-state exit, one owner, parked items — §6e's three checks (own-track load says what it left out, parked count by event, the wrap runs `state-archive.py` and the gate with `--track`; checks 1–2 run by hand in the cleanup session, 3 on its own wrap `e38bb8e1`). Still unproven: the phrase "integrate the protocol" (2026-11-12). The `--track` load is proven: 6 of the 7 working Checkpoint sessions
  since 2026-11-12 ran it as their first or second command; the seventh, a
  20-call audit of another session's fix (2026-11-13 01:03), never loaded a
  track — worth knowing, not worth a rule yet.
- **Offered to the user 2026-11-12, not asked for — do not start unasked:**
  (a) keep a small working-notes file per session and re-inject it after a
  compaction (11 of 18 Checkpoint sessions auto-compacted; about 1,000
  characters of rules come back and none of the state); (b) the mini-wrap entry
  replaces the full handoff entry the next session needs (recorded in
  Checkpoint's D-106); (c) a "how we do this" line in the handoff for routines;
  (d) one resumed session received 4 of 8 hook parts (seen once, 2026-11-01,
  cause not found). ((e), a triage table for Checkpoint's shared state and
  `→all` items, became the 2026-11-18 template change and Checkpoint's §6e
  cleanup.) ((f), `ledger-archive.py --retag`, was asked for and built 2026-11-18.)
- **Lessons flagged 2026-11-12 and 2026-11-18: written 2026-12-02** (the first two,
  with the 2026-12-01 one, as the section "Three later findings on the same budget" of
  `shared-budget-caps-relocate-mass.md`; the import one as a section of
  `hook-output-string-cap-measure-what-arrives.md`). As they were flagged: a check that only reports gets ignored; it
  has to be able to stop the work (Checkpoint's budget, seven weeks). And
  2026-11-18: a ceiling stops growth but shrinks nothing — whatever every reader
  pays for needs an exit, or it only accumulates (`PROTOCOL.md` #11). And
  2026-11-18 `*kbdoc`: a Claude Code `@import` whose path has an unescaped space
  loads nothing, without a word, and an install check that compares text says OK
  forever. Verify what loads by asking a session to quote the file (on this
  desktop the global rules were never in context, 2026-09-08 → 2026-11-18).
  Candidate home, to check when it is written: an extension of
  `hook-output-string-cap-measure-what-arrives.md` (the same rule: measure what
  arrives, not what was written).
- **Harness repo as a plugin for the buddy** (user asked "can we do that", 2026-10-20;
  plan given, four decisions unanswered): private or public · scripts in the plugin
  vs copied per repo · buddy on `main` under track rules vs his own branch with a
  light mode · keep the Checkpoint-grown defaults or strip to the core. Separate
  repo, not in the KB. Unverified before building: whether plugin skills answer to
  plain `/start` or need a `harness:` prefix, and whether Claude Code prompts a
  collaborator to install a project-enabled plugin. Do not start unasked.
- **A version-agnostic upgrade path** (user, 2026-09-21). The v1-vs-v2 notice
  hardcodes "v2" in the hook, `PROTOCOL.md` and the README. Seed in place:
  `protocol_config.CURRENT_PROTOCOL_VERSION` + `UPGRADE_SCRIPTS`, both unused.
  Not built: a global `/upgrade` command, a generic start-hook message naming the
  two version numbers, multi-hop dispatch. Do this before v3, not after.
- **Sync the other protocol projects** to the current template, each in its own
  session ("integrate the protocol"). Since 2026-11-18 (§6f) a project that has not
  synced reads `PROTOCOL.md` by hand at session start (the entry says to); the sync
  makes its hook deliver it. Order: BuddySystem first (v2, 3 tracks), then the
  single-track ones at any quiet point. Procedure: `MIGRATION.md` §6d (it
  includes §6c's parts wiring, since the sync copies `settings.json`).
- **Two untracked files at the KB root await the user's call** (never delete):
  `react19.md` (2026-09-09; drop it + one pointer in `references.md`, or turn it
  into a verified checklist) and `do_for_checkpoint.md` (2026-09-21; the v2
  migration brief, obsolete since 2026-09-22).
- **Found by the 2026-11-18 tidy-up's review, not fixed:** the start hook's directive says
  "run git status/log only if the user asks or the cross-check needs it", while `/start`
  Step 5 and `PROTOCOL.md` say to run the working-tree check every session. One of them
  should change; changing the directive changes every project's start payload.
  (2026-12-01: plan B item 1 in `docs/start-load-2026-12-01/FINDINGS.md` shortens the
  directive to a trigger and settles this in the same edit.)
- **Template debt, found at the 2026-11-19 wrap:** `protocol_config.py` is 804 lines
  (732 before the rules-delivery change; hard cap 800). Projects' file caps skip
  `.claude/`, so no wrap stops on it. Split candidate: its global-install discovery
  section (`GLOBAL_IMPORT_RE` onward), a concept of its own. `session-start-context.py`
  is 1,557 lines (1,539 before), older debt. Split by concept at a quiet point, never
  to pass a number.
- **The other machines' KB path is unknown.** With no space in it, the old install
  did import `PROTOCOL.md` everywhere, and its next `install-global.py` is the saving
  (about 24,400 bytes out of every session outside a protocol project); with a space,
  the same as here.
