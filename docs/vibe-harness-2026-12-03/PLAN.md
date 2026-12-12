# Clean-Slate Harness Plan: "Baton + Vault" (`vibe-harness`)

_Saved: 2026-12-03 — **Pauses A, B, and C BUILT & TESTED** in `vibe-harness/`. Ready for live real-world test in Claude Code & Antigravity._

---

## Why We Are Building From Scratch (Supersedes `docs/start-load-2026-12-01`)

Ten separate, well-tested fixes to `claude-project-template` between 2026-09 and 2026-12 failed to stop startup drift, mid-session forgetting, and `/end` wrap friction. Inspection of the template scripts and Checkpoint measurements identified five structural causes that incremental patching cannot fix:

1. **Four overlapping Markdown files acting as a database** (`CURRENT_STATE.md`, `SESSION_LEDGER.md`, `HANDOFF_LOG.md`, `ROADMAP.md` spine) — LLM edits default to copy-forward, parallel tracks collide on shared prose files in git, and ~2,400+ lines of regex parsers are required to read them back.
2. **Backlog-nagging at session start (the `D-110` bug)** — `session-start-context.py` (lines 753–805) rips every `DECIDE:` item in a track out of the ledger (even if parked or weeks old on an unrelated topic), forces it to `#1` under `YOUR CALLS`, commands the AI to raise it in the start report, and dumps all open track ledger items + `ROADMAP` history + `Shared services` bullets alongside it. Fresh sessions get hijacked by old side quests instead of continuing the active thread.
3. **~88KB of startup instruction dilution** — ~63KB of uncounted rules (`PROTOCOL.md` + `CLAUDE.md` + `WORK_STYLE.md` + `PROTOCOL_ENTRY.md`) plus ~25KB of state payload load before the first user message, causing "lost in the middle" skimming and rule misses.
4. **Mid-session compaction amnesia** — 20 auto-compactions across 18 Checkpoint sessions wiped loaded track state and early Pause-Point decisions while re-injecting generic rules, leaving `/end` to summarize from a faded summary.
5. **End-loaded state saving (`/end` as the save button)** — Closing a terminal early loses unwrapped context (e.g., the 9-day Desktop 1.9.0 gap), and when `/end` does run, a tired model executes a 16-step prose ceremony and does destructive "text surgery" on titles/handoffs to pass the 25KB budget gate.

---

## Founder Rulings (2026-12-03)

1. **Clean slate:** Retire hand-edited `CURRENT_STATE.md` / `SESSION_LEDGER.md` / `HANDOFF_LOG.md` and the 15-script v1/v2 machinery. Build `vibe-harness/` cleanly alongside `claude-project-template/` so existing projects keep working undisturbed until migrated.
2. **Dual-tool native (Claude Code + Antigravity):** Must work seamlessly in both **Claude Code** and **Antigravity (Gemini)** across machines, sharing the exact same repo state and project instructions.
3. **Core principle:** Session handoff state carries **only** what the next session needs to continue the active thread — what's next and temporary session context that isn't already in permanent docs (`AGENTS.md`, design guidelines, feature specs, `DECISIONS.md`).

---

## Architecture: Three Strict Buckets, Zero Overlap

### 1. The Baton (`.vibe/batons/<track>.json` — **The ONLY State Loaded at Start**)
One structured JSON file per track (`desktop.json`, `android.json`, or `main.json` for single-track repos), **overwritten in place** via CLI (`vibe save`). Stays **~1.5–2.5KB forever** — zero budget gates, zero multi-part hook slicing, zero parallel-track git merge conflicts.

Fields:
- `active_goal`: The multi-session feature/flow currently in progress *(e.g., "Desktop v2 Redesign Mock")*.
- `ephemeral_context`: Short list of temporary decisions, rejected options, mock paths, or gotchas for *this* thread not yet in permanent docs *(cleared when the thread finishes and durable truths move to permanent docs)*.
- `last_did`: What the last Pause-Point or wrap finished and verified.
- `next_step`: Exact next action for the incoming session.
- `if_fails`: One-line contingency if the happy path fails.
- `active_files`: The 2–6 files currently in play.
- `pings`: Cross-track 1-line inbox (`vibe ping android "..."`) — replaces the 4,400-char `Shared services` wall; cleared as soon as the receiving track handles it.
- `checkpoint_commit` & `updated_at`: Auto-stamped from `git rev-parse HEAD` so unwrapped commits on that track's owned paths are detected deterministically.

### 2. The Vault (`.vibe/vault.jsonl` — **Zero Startup Tokens**)
Structured JSONL store for deferred tasks, bugs, ideas, parked items (`until <event>`), and unrelated `DECIDE:` calls (`D-110`, etc.), managed via CLI (`vibe defer`, `vibe list`, `vibe done`, `vibe park`).
- **Hard rule:** Never injected at session start (unless explicitly attached as a `blocker` on the current `active_goal`).
- **When surfaced:** Only when finishing an active thread (`vibe finish` lists ready items + `DECIDE:` calls for that track so the user picks the next thread) or on explicit query (`vibe list --track <name>`).

### 3. Permanent Docs (Read on Demand Only)
- **`AGENTS.md` (<120 lines):** Single source of app identity, locked stack, folder map, run/check commands, and permanent app gotchas. `CLAUDE.md` becomes a 1-line `@AGENTS.md` include so **Claude Code and Antigravity read the exact same file**.
- **`DECISIONS.md`, `DESIGN_GUIDELINES.md`, `ROADMAP.md`, `CODEBASE_INDEX.md`:** Never injected at startup; read on demand when relevant and updated at feature close.

---

## Session Lifecycle

1. **Session Start (~5–7KB total instead of ~88KB):**
   - Unified `SessionStart` hook (`vibe hook session-start`, auto-detecting Claude Code vs Antigravity JSON protocol).
   - Runs worktree/branch check + `git fetch` sync guard.
   - Single-track: injects Baton + live git check immediately. Multi-track: shows crisp 1-line-per-track summary and instructs running `vibe load <track>` once the track is known.
   - **Auto-recovery:** If `git log <checkpoint_commit>..HEAD -- <track_paths>` is non-empty, `vibe load` prints an explicit **UNWRAPPED COMMITS** banner with commit subjects + touched files at Line 1 before `next_step`.
   - Agent gives a **3-line read-back** (active thread + context, next move, git/health line) and waits.
2. **During Work — Save at Every Pause-Point (`vibe save`):**
   - Run alongside every verified Pause-Point commit (Pause A, B, C).
   - **Compaction-proof:** `compact` hook (Claude Code) / mid-session reload re-injects the track's live Baton JSON so earlier Pause-Point context is never lost.
   - **Window-close-proof:** Closing the app without `/end` leaves the Baton accurate as of the last Pause-Point.
3. **Session End (`vibe end` — 5 Seconds, Deterministic):**
   - Runs `check_command` (when code paths changed), `scan-secrets`, `file-caps` (500/800 + `twin_exempt`), and `CODEBASE_INDEX.md` check for new files.
   - Verifies Baton `checkpoint_commit` is current, appends a compact audit record to `.vibe/history.jsonl` (never loaded at start), commits & pushes track files cleanly.
   - Delegates any queued `*kbdoc` lessons (`.vibe/lessons.jsonl`) to a background subagent so the main session never bogs down.

---

## 3-Pause Build Plan (Resume Here)

- **Pause A — Core `vibe.py` CLI Engine + Automated Tests:**
  Build `vibe-harness/project/.vibe/vibe.py` (`init`, `start`, `load`, `save`, `defer`, `done`, `park`, `list`, `ping`, `finish`, `end`, plus secret scan, file caps, index check, and unwrapped-commit recovery) and run an automated test suite covering single-track, 5-track, unwrapped-session, and compaction flows.
- **Pause B — Dual Claude Code + Antigravity Wiring & Slim Global Rules:**
  Distill global `WORK_STYLE.md` (~3KB), wire `.claude/settings.json` + `.agents/hooks.json` + commands/skills for both Claude Code and Antigravity, and build `vibe-harness/install.py` to install global configs into both `~/.claude/` and `~/.gemini/config/` in one run.
- **Pause C — Non-Destructive `import-v2` Migrator & Real-Data Dry Run:**
  Build `vibe import-v2` to convert an existing repo's `protocol.json`, `CURRENT_STATE.md`, `SESSION_LEDGER.md`, `HANDOFF_LOG.md`, and `LESSONS_QUEUE.md` into `.vibe/` (archiving originals under `docs/archive-v2/`), and rehearse it on a temp copy of Checkpoint / BuddySystem to inspect exact before/after startup payloads before touching any live repo.
