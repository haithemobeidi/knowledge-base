<!-- Moved from CURRENT_STATE.md when the Knowledge Base moved onto vibe-harness, 2026-12-15: everything but the NEXT ACTION and the open loops (the next step lives in `.vibe/batons/main.json`, every open loop in the Vault). The original is whole in `docs/archive-v2/CURRENT_STATE.md`. Read on demand, never loaded at start; keep it current at feature close. -->

# Knowledge Base — App state

## The board (as of 2026-12-12)

**THE BOARD IS BUILT, WRITE-BACK AND ALL (Checkpoint D-125; 2026-12-12, second session). NEXT: THE FOUNDER USES IT, AND A CHECKPOINT SESSION UPDATES THE HARNESS THERE SO ITS AGENTS APPLY WHAT HE CHANGES.** **Open it:** the Board icon on the Desktop, or `Board` in the KB folder (`Board.cmd`; `Board.command` on a Mac; `python vibe-harness/dashboard/serve.py --open` anywhere). **It is a window of its own now (the founder, 2026-12-12, asked "should we make it a desktop app?" and picked the middle option): the browser's app form in a private instance that is the board's alone; closing the window stops the helper; the read-only `board.html` is gone.** A real desktop app (tray icon, notifications, start with Windows) was weighed and left: a build on each of four machines and a rebuild at every change, worth it only if he wants those three things. What it is, every action and what the sessions get, how a change lands and what keeps it safe: `vibe-harness/README.md` → "The board". **What the founder ruled, in his words:** layout "focus works but i should be able to collapse any column, i like that"; details "do expand, not side panel"; motion "glide is fine"; "make sure you move the board to the kb folder too"; on the six design calls "whatever you recommend ... take what we can from jira that makes sense for us and just go at it, don't worry about pauses ... do the whole thing" (so: changes wait in an outbox a session applies; a pick lasts until done or unpicked; a launcher in the KB folder; projects not yet moved stay visible read-only; "active" is a commit in 30 days); "whatever you think is the most optimal way to manage this as someone who only vibe codes with agents"; "i want the agents to be able to react based on my changes/edits in that board ... like if i say 'don't do' or whatever or 'disregard' or 'defer' etc. ... or maybe i add notes to it?"; "a little buddy on the corner to ask questions about the projects ... it should just use sonnet at most ... like 'find me any open tasks regarding the homepage'". **What exists** (commits `c8ca7e8`, `3a06fc0`, `90f6d29`, `79e16d9` and the wrap commit after them; 31 tests in `vibe-harness/tests/`, all green; the tester agent in headless Edge on a sandbox: 21 of 21 on the actions, 12 of 12 on the assistant's panel with the real Claude Code answering in 5 to 9 seconds): the engine side in `vibe-harness/project/.vibe/` (`board_outbox.py`, `vibe pick` / `unpick` / `board`, a lock on the Vault and batons, hooks that tell a running session after a tool call and with the user's message); the helper `dashboard/serve.py` (loopback, a secret per launch, Host and Origin checked, a content policy); the page (`dashboard/page/`: the actions in plain intent words, Undo, the waiting list, a Done column for 14 days, marks and their filters, New item); `dashboard/ask.py` (questions answered by `claude -p`, sonnet or haiku and nothing larger, read-only over a copy of the board's data in `~/.vibe/board-ask/`); `board.html` at the KB root as a read-only snapshot (ignored by git; `build.py` refuses any path a commit could carry). **The first real launch flooded his screen with terminals (2026-12-12, fixed the same hour, `b57bd94`):** started with no console, the helper got a terminal window from Windows for each of about 45 git commands a read, a read a minute and at every click back into the page; he had to shout stop. Now nothing the helper starts can get a window, a repeat read starts no program, the page has a Stop button and `serve.py --stop` exists; proven by starting it as the launcher does while sampling the screen (sandbox: 287 looks, real launcher on the real projects: 479 looks, no terminal either time). **Anything this board starts is proven by its real double-click path, watching the screen, before it is called done.**

## vibe-harness

**vibe-harness is merged with the protocol and live on Checkpoint (2026-12-12, Checkpoint D-124, nothing cut).** Gemini's 2026-12-03 build (baseline `c3b07a8`) plus Pause A `9915b49` (the migration keeps every word: items verbatim, the newest handoff whole, APP_STATE, per-track watermarks, merged settings, the count line, If-it-fails and Confirm required), Pause B `0d5389f` (a 2,883-char rules card replaces the 27,600-char PROTOCOL.md in a harness repo; per-track rules docs; one writer; the template's PROTOCOL_ENTRY and global /start, /end recognise `.vibe/`), `3957bcb` (`vibe kind`), `636e21b` (`vibe note`, the archive skipped by the checks). A fresh Checkpoint session: 45.1k tokens before the first message (was 61.8k), the desktop start 2,389 + 2,947 + 4,857 chars (was 32,456 + 20,185). How to move another project: `vibe-harness/README.md` → "Moving a project over"; each in its own session, every session in that checkout closed. The global work style is unchanged (rewritten without cutting words it saved 353 bytes).

## Template rollout

The template is the KB's real deliverable. This table is what "where do we stand" means here.

| Project | Protocol | Synced to template | Notes |
|---|---|---|---|
| `claude-project-template` | **v2**; load by track, the `/end` budget gate and the lessons queue since 2026-11-12 (`23dc02b`); shared-state exit, one owner per item, parked items since 2026-11-18, plus `file_caps.twin_exempt`, `ledger-archive.py --retag` (its in-place half now `ledger_items.py`) and a `PROTOCOL.md` cut to 28,796 bytes the same day; later that day the rules leave `~/.claude/CLAUDE.md` for each protocol project's start hook (`protocol-rules.py`, §6f) and the global imports escape spaces | — | canonical |
| Knowledge Base (this repo) | **vibe-harness** (moved 2026-12-15, the founder's pick) | n/a: its own engine copy; refresh with `python vibe-harness/install.py --project .` after an engine change | single track; before: two plain state docs and no machinery, now whole in `docs/archive-v2/`; its open loops are Vault items |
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

**The Mac (2026-12-15):** the KB pulled (87 commits) and `install-global.py` rerun; `--check` prints OK; the clone's path has no space, so its old imports did load. Checkpoint there already had the current engine. Its claude.ai connectors, Artifact and skill sync are switched off in its per-machine `.claude/settings.local.json` (the harness README's step 3).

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

## Proven live

- **Proven live 2026-11-18 on Checkpoint:** the shared-state exit, one owner, parked items — §6e's three checks (own-track load says what it left out, parked count by event, the wrap runs `state-archive.py` and the gate with `--track`; checks 1–2 run by hand in the cleanup session, 3 on its own wrap `e38bb8e1`). Still unproven: the phrase "integrate the protocol" (2026-11-12). The `--track` load is proven: 6 of the 7 working Checkpoint sessions
  since 2026-11-12 ran it as their first or second command; the seventh, a
  20-call audit of another session's fix (2026-11-13 01:03), never loaded a
  track — worth knowing, not worth a rule yet.
