---
stack: [any, claude-code, llm-agents, context-engineering, observability]
kind: gotcha
last_verified: 2026-12-12
---

# A budget is only as real as the channel it travels through — Claude Code caps one hook string at 10,000 characters

**One-liner:** Claude Code caps every string a hook returns (`additionalContext`, `systemMessage`, `initialUserMessage`, plain stdout) at 10,000 characters, measured per string, and replaces anything longer with a 2,000-character preview plus the path of a file it does **not** ask the model to read. A session-start payload budgeted at 25,000 characters therefore arrived as its first 2,000 for a month, every session, and nothing in the protocol could see it because the protocol measured what was sent and never what arrived.

## The shape

You design a budget for something a consumer receives. You pick the number from a ceiling you know about (here: the 25KB Claude Code puts on its own auto-loaded `MEMORY.md`). You measure your producer against that number faithfully. But the artifact does not reach the consumer directly — it goes through a channel with its own, lower, cap, and the channel degrades silently: it does not fail, it delivers a *plausible* truncation that looks like the whole thing to a reader with no memory of what the whole thing should be.

The telltale: the receiver behaves as if the first screen of content is all there is. Directives placed at the end of the payload for recency are the first casualty.

## The measured case (Claude Code session protocol, 2026-09-20 → 2026-10-19)

A `SessionStart` hook assembled state docs, a ledger manifest, a spine, handoff entries and a cross-check directive into one `additionalContext` string. The budget was 25,000 characters; the live project's payload was 160,000 before its v2 migration and 47,813 after. Evidence on disk in the session directories (`tool-results/hook-*-additionalContext.txt`):

```
overflow files written by the harness:   38 session starts, 2026-09-20 → 2026-10-02
size before migration:                   160K – 179K
size after migration:                    38K – 49K
smallest overflow file anywhere:         11,186 chars   (none under 10,000 — the cap is real)
sessions that read the file back whole:  7 of 38
```

The docs (code.claude.com, hooks reference) state it plainly: strings "are capped at 10,000 characters"; "Claude Code measures each string on its own, even when several hooks run for the same event"; over the limit it "saves the output to a file in the session directory and replaces it with the file path and a preview of up to the first 2,000 characters"; "Claude Code doesn't ask Claude to read the file." No setting raises the cap.

What the 2,000-character preview contained: the sync line and the top of CURRENT_STATE. What it did not: the track-gate directive, the manifest, the spine, the handoff entry — everything the budget had been designed to protect. A budget checker ran at every `/end` and reported 172–191% of budget, which everyone read as "shrink the docs", not "nothing is arriving".

## The fix pattern

1. **Split delivery, keep the budget.** The cap is per string, so wire the same hook N times (`--part 1 … --part N`); each invocation emits one slice under the cap. The budget (25,000) stays the enforced number; the deliverable ceiling (N × slice) is a safety net, not a licence.
2. **One decision, many emitters.** Parallel invocations must not each fetch and each decide. Invocation 1 builds everything, writes the slices to a per-session cache keyed by the hook's `session_id`, and emits slice 1; the others wait for a cache newer than their own start (a `resume` re-fires the hook with the same id, so an old cache must not count) and emit their slice or nothing. A "refuse, you are behind origin" verdict is then one part and silence from the rest, never a refusal in one part and stale documents in six others.
3. **Label every part** ("part n of m") because the harness gives no ordering guarantee, and put the directive in part 1 — the only part guaranteed to exist.
4. **Make overflow loud.** Parts beyond the wired entries cannot be delivered; the last deliverable part must say which sections were dropped. An absence produces no signal.
5. **Measure delivery, not just size.** The budget checker now reports parts, entries wired, and fails on "undeliverable" separately from "over budget". The same check also flags the legacy wiring (hook wired once, payload over 10,000) — the exact state that went unnoticed for a month.

## The general lesson

Measure what arrives, not only what is sent. Every hop between producer and consumer — a hook output cap, a message size limit, a log line truncation, a UI that shows the first N characters, an email client that clips — can substitute a plausible fragment for the whole, and the fragment is most convincing to the reader who has never seen the whole. When you set a budget, find the lowest cap on the path and verify the first real delivery end to end (here: `grep` the session directory for overflow files; seven of them with a same-size sibling meant the file *was* sometimes read back, which is why the failure was intermittent rather than total).

## The same failure one layer up: an import that loads nothing (2026-11-18)

The rules this payload belongs to were themselves not arriving. `~/.claude/CLAUDE.md` imported two files with lines like `@C:/Users/…/Vibe Projects/Knowledge Base/…/WORK_STYLE.md`. Claude Code ends an `@` import path at the first unescaped space and skips a path it cannot open, without a word. From the day that install was written (2026-09-08) to the day it was measured (2026-11-18), no session on that machine had either imported file in context. Sessions still mostly behaved, because a start hook, two commands and the project files repeated enough of the rules, and that is what hid it.

The install check compared the text of the import lines with the text it expected, and said OK for ten weeks. What proved the gap was asking: a `claude -p` session with its tools disallowed, told to list its memory files and quote the imported ones. It listed one file and could quote neither.

- **Escape the spaces** (`Vibe\ Projects`): the same session then quoted both files.
- **A fenced `@` line is not imported.** Useful when a path must stay in the file for scripts to find but must not load.
- **Files under Claude Code's own temp folder never load**, fenced or not, so a test fixture placed there proves nothing. The control has to be able to pass.
- **Token counts are not the proof.** Two identical `claude -p` runs differed by about 3,000 tokens.
- **Check what loads, not what is written.** The install check now reads each path the way Claude Code does and names any import line that resolves to nothing.

Only a quote proves a file is in context.

Related: [shared-budget-caps-relocate-mass.md](./shared-budget-caps-relocate-mass.md) (the budget this cap sat above, and why the total is the only honest number), [handoff-for-a-reader-with-no-memory.md](./handoff-for-a-reader-with-no-memory.md) (why a truncated handoff reads as complete).

## Measuring the whole start: `/context` in a fresh session (2026-12-11)
To see what a Claude Code session pays before any work, run `/context` as the very first thing in a FRESH session, before any message, and do not estimate from file sizes. On Playmoir it showed 61.8k tokens: the built-in core 21.9k, the CLAUDE.md files and memory index 18.7k, MCP connectors 9.8k, skills 6.7k. Two traps in reading it: the "deferred" MCP and system tools it lists (93k there) are NOT in the total; and markdown docs ran about 3 characters per token, not 4 (55 KB of memory files came to 18.7k tokens). Three per-project switches in `.claude/settings.local.json` cut the connector side: `enableArtifact: false`, `disableClaudeAiConnectors: true` (all claude.ai connectors at once; `/mcp` toggles one), `syncClaudeAiSkills: false` (ignored in the committed `settings.json`). The first two took effect in the running session (Claude Code words it "blocked by the organization's managed policy"). Claude in Chrome cannot be switched off per project. And typing `/start` where a SessionStart hook already loads the state pays for the procedure twice.

## Compare start costs after the track loads, not only before the first message (2026-12-12)
On Playmoir, `/context` run before any message showed 3.9k then 2.0k tokens of messages while the v2 start hook was injecting about 32,000 characters of protocol rules and start summary (the session received all of it: it was in that session's own context). After the move to the vibe harness the same snapshot showed 4.3k, with a much smaller hook text inside it. Why the old hook text did not show in that snapshot is not established. What it means in practice: compare two setups after the first message (here, after naming the track, which also brings the track's own load), and read the injected sizes in characters from the hook itself; a pre-message snapshot alone made a 20,000-character saving look like 2k.

## A running session keeps the hooks it started with (2026-12-12)
Migrating a repo's session harness from inside a session (moving `.claude/scripts/` to an archive and rewriting `.claude/settings.json`) left that session firing the old hooks: every tool call reported "can't open file .../track-new-file.py" until the session ended, while a new session picked up the new hooks at once. Harmless, but expect it; or run the migration from a plain terminal, then start fresh.
