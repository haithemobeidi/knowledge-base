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

**THE BOARD IS BUILT, WRITE-BACK AND ALL (Checkpoint D-125; 2026-12-12, second session). NEXT: THE FOUNDER USES IT, AND A CHECKPOINT SESSION UPDATES THE HARNESS THERE SO ITS AGENTS APPLY WHAT HE CHANGES.** **Open it:** the Board icon on the Desktop, or `Board` in the KB folder (`Board.cmd`; `Board.command` on a Mac; `python vibe-harness/dashboard/serve.py --open` anywhere). **It is a window of its own now (the founder, 2026-12-12, asked "should we make it a desktop app?" and picked the middle option): the browser's app form in a private instance that is the board's alone; closing the window stops the helper; the read-only `board.html` is gone.** A real desktop app (tray icon, notifications, start with Windows) was weighed and left: a build on each of four machines and a rebuild at every change, worth it only if he wants those three things. What it is, every action and what the sessions get, how a change lands and what keeps it safe: `vibe-harness/README.md` → "The board". **What the founder ruled, in his words:** layout "focus works but i should be able to collapse any column, i like that"; details "do expand, not side panel"; motion "glide is fine"; "make sure you move the board to the kb folder too"; on the six design calls "whatever you recommend ... take what we can from jira that makes sense for us and just go at it, don't worry about pauses ... do the whole thing" (so: changes wait in an outbox a session applies; a pick lasts until done or unpicked; a launcher in the KB folder; projects not yet moved stay visible read-only; "active" is a commit in 30 days); "whatever you think is the most optimal way to manage this as someone who only vibe codes with agents"; "i want the agents to be able to react based on my changes/edits in that board ... like if i say 'don't do' or whatever or 'disregard' or 'defer' etc. ... or maybe i add notes to it?"; "a little buddy on the corner to ask questions about the projects ... it should just use sonnet at most ... like 'find me any open tasks regarding the homepage'". **What exists** (commits `c8ca7e8`, `3a06fc0`, `90f6d29`, `79e16d9` and the wrap commit after them; 31 tests in `vibe-harness/tests/`, all green; the tester agent in headless Edge on a sandbox: 21 of 21 on the actions, 12 of 12 on the assistant's panel with the real Claude Code answering in 5 to 9 seconds): the engine side in `vibe-harness/project/.vibe/` (`board_outbox.py`, `vibe pick` / `unpick` / `board`, a lock on the Vault and batons, hooks that tell a running session after a tool call and with the user's message); the helper `dashboard/serve.py` (loopback, a secret per launch, Host and Origin checked, a content policy); the page (`dashboard/page/`: the actions in plain intent words, Undo, the waiting list, a Done column for 14 days, marks and their filters, New item); `dashboard/ask.py` (questions answered by `claude -p`, sonnet or haiku and nothing larger, read-only over a copy of the board's data in `~/.vibe/board-ask/`); `board.html` at the KB root as a read-only snapshot (ignored by git; `build.py` refuses any path a commit could carry). **The first real launch flooded his screen with terminals (2026-12-12, fixed the same hour, `b57bd94`):** started with no console, the helper got a terminal window from Windows for each of about 45 git commands a read, a read a minute and at every click back into the page; he had to shout stop. Now nothing the helper starts can get a window, a repeat read starts no program, the page has a Stop button and `serve.py --stop` exists; proven by starting it as the launcher does while sampling the screen (sandbox: 287 looks, real launcher on the real projects: 479 looks, no terminal either time). **Anything this board starts is proven by its real double-click path, watching the screen, before it is called done.** **NOT DONE, IN ORDER:** (1) **Checkpoint's own copy of the engine predates all of this**, so the board accepts changes to Checkpoint and shows them waiting, with a line saying its harness needs one update, and nothing there applies them yet. A Checkpoint session does it, never from here and never with another session open in that checkout (one had uncommitted work there this session): `python "<KB>/vibe-harness/install.py" --project .`, read the diff (the engine files, `.claude/settings.json` gains a `UserPromptSubmit` hook, `end.md` gains one sentence), commit as one commit, then `vibe board`. The same session removes `scripts/generate-board.mjs`, repairs the Vault's stamped dates (Open loops) and closes D-125 with a `vibe note`. The founder says "update the harness from the Knowledge Base" there. (2) **Push**: this session's commits are local (`git log origin/main..HEAD`); the other machines get the board with a `git pull`. (3) **Only a moved project can be changed on the board** (today Checkpoint, 116 of 213 items): each other project moves in its own session (`vibe-harness/README.md` → "Moving a project over"). (4) **Left out on purpose, first to add if he misses them:** drag and drop between columns (the buttons do the same); the assistant's answer arriving word by word (it arrives whole, 3 to 7 seconds on the sandbox); a colour that stays with a project (the three busiest get blue, orange, aqua; the dataviz validator allows three side by side); a mid-session notice in Antigravity (its hooks take no added context; its next start applies and reports). (5) **Unproven on real data:** a real Checkpoint session reacting mid-work (proven on a sandbox through the hook's own output, not inside a live Claude Code session), and the assistant inside the page on the real board (asked once from the command line over the real 214 items: a right answer with links in 18 seconds; its index there is about 53,000 characters a first question).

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
| Stash | **vibe-harness** (moved 2026-12-13, its `ad913a2`) | n/a: the harness engine is copied in by `install.py` | single track; went v1 → harness directly (`install.py --migrate` reads v1); the 2026-11-07 session's uncommitted work committed on its own first (its `f5d02a5`); the v1 docs and scripts whole in its `docs/archive-v2/`; its 7 `kbdoc` ledger items moved whole to its lessons queue |
| Interview-Prep, Texsmith, Nuveen-Reporting, Tagsmith, armada-odin3 | v1, single track | behind (the last three also predate the 2026-10-20 parts wiring) | same: nothing about their start changes |
| CLI-LLM-Hub | **vibe-harness** (moved 2026-12-13, its `8ff3c42`) | n/a: the harness engine is copied in by `install.py` | single track; went pre-layering → template v2 → harness in one session (its `b661d10`, `854f4b7`, `8ff3c42`); the v2 docs and scripts whole in its `docs/archive-v2/` |
| TrainerKit, D4-Optimizer, MPV-Cinema, namesmith | pre-layering (own root PROTOCOL.md) | never installed | migration per `MIGRATION.md` §1–6, then `vibe-harness/install.py --migrate` |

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

- **Two template migration traps, found moving CLI-LLM-Hub (2026-12-13); they matter for the four pre-layering projects still to move.** (1) `migrate-docs-v2.py` only knows Checkpoint's section names ("what the last session", "shared", "things to watch"): on a CURRENT_STATE with other headings ("Last 3 things done", "Next priorities", "Waiting on the user", "Workflow status") it would keep only the preamble and Active blockers, and its conservation check would then warn. CLI-LLM-Hub's move was done by hand under the same move-never-delete rule. Fix: treat every section that is not kept as parked-for-a-ruling, not only the listed ones. (2) `MIGRATION.md` §6's hook test builds the Write event from `$(pwd)`; in Git Bash on Windows that is `/c/Users/...`, which Windows Python resolves outside the project, so the Write half reports a failure the hook does not have. Fix: `$(pwd -W)` on Windows, or build the event in Python.
- **Two harness migration traps, found moving Stash from v1 (2026-12-13); they matter for the five v1 projects still to move.** (1) `migrate_v2.parse_state_and_handoffs` lets the newest handoff's **Next** overwrite the baton's next step taken from CURRENT_STATE's NEXT ACTION. When the last session updated CURRENT_STATE but never wrote a handoff entry (Stash's 2026-11-07 session), the baton points at superseded work (Stash: the old tree, not v6). Caught by reading the baton after `--apply` and fixed with `vibe save`. Fix: keep the NEXT ACTION as the next step, or take the handoff's Next only when the entry is newer than CURRENT_STATE's last update. (2) A v1 ledger predates the lessons queue, so its `kbdoc:` items arrive in the Vault as tasks. Stash's seven were moved by hand to `.vibe/lessons.jsonl` (whole, with their ID and date) and closed with a pointer. Fix: route `kbdoc:` items to lessons.jsonl in the migration. Minor: `handoff_entries` also parses the log's fenced template example (`## YYYY-MM-DD HH:MM | <track> | ...`) as an entry; harmless while a real entry follows it.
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
