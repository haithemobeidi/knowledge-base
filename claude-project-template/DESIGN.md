# Why the protocol is shaped this way

**Read this when you want to know *why*, not *what*.** The rules in force are in `global/PROTOCOL.md` (short, auto-loaded every session). This file holds the design reasoning, the measurements that forced each decision, and the external evidence — it is never auto-loaded and an agent should not read it during normal work.

Written 2026-09-20, from an audit of the v1 protocol running live on a three-track project with 153 sessions of history.

---

## The purpose, in one sentence

**Make session N+1 start exactly where session N stopped, using the least reading that makes that true.**

Every rule either serves that or it is ceremony. When a rule is in question, this sentence settles it.

Two corollaries that do a lot of work:

- **The codebase answers "how does this work?"** The protocol answers "where are we and what is next." A protocol document that starts explaining the app has taken on the codebase's job and will go stale doing it.
- **A document's cost is what it costs *at every session start*, not what it costs to write.** A 60KB file that is never auto-loaded is free. A 6KB file that is injected every session is not.

---

## What went wrong in v1

v1 was correct in architecture and failed in exactly one predictable way. The audit measured it rather than guessing.

### The measurement

The `SessionStart` hook on the live project injected **163,478 characters — roughly 41,000 tokens — before the user typed anything**:

```
 92,368   docs/CURRENT_STATE.md
 60,494   docs/SESSION_LEDGER.md   (88 open items, truncated at injection)
  4,382   ROADMAP.md spine
  3,522   last handoff line per track
  2,219   last 5 handoff lines
```

For scale: Anthropic's own illustrative worked example of everything auto-loaded at a Claude Code session start — system prompt, memory index, environment, MCP tool names, skill descriptions, both CLAUDE.md files — totals about **7,850 tokens**. v1 was running at five times a normal full startup payload, in project state documents alone.

### The pattern

Sorting every v1 rule by how it was enforced produces a clean split:

| Enforcement | Rules | Outcome |
|---|---|---|
| A script | worktree guard, sync guard, index queue, clean-tree check, secret scan, file caps, injection truncation | **All holding** |
| Discipline at `/end` | ledger open count ≤ 30, prune closed after 7 days, route items older than 45 days, handoff summary ≤ 300 chars, "overwrite, do not append" | **All failed** |

Concretely: 88 open ledger items against a soft max of 30; 88 closed lines unpruned against a 7-day rule; 17 items past the 45-day line, listed every session and never actioned; **402 of 442 handoff lines over the 300-character cap** (mean 754, max 5,166); and `CURRENT_STATE.md` grown to 30 sessions of accumulated narrative.

This is v1's own documented lesson #1 — *"a protocol step with a discretionary skip clause is not a step"* — firing against v1's own bookkeeping.

### The mechanism nobody caught

v1's ledger caps worked. The ledger came down from 397KB to 259KB and stayed down. But **the mass moved to the one adjacent document with no cap.** On the day of the v1 audit, `CURRENT_STATE.md` was 5,968 characters. Twelve days later it was 92,900.

```
2026-09-08    CURRENT_STATE  5,968    ← v1 audit day
2026-09-12    CURRENT_STATE 23,202
2026-09-20    CURRENT_STATE 92,900
```

Three reasons it was missed, all structural rather than careless:

1. **The audit measured the suspect document, not the payload.** It counted the ledger because the ledger was the problem. Nobody summed what the hook emits. A per-document cap relocates mass; only the aggregate shows where it went.
2. **A template cannot exhibit a growth bug.** This repo's `project/docs/CURRENT_STATE.md` is 48 lines of placeholders and always will be. Auditing the template tells you whether the rules cohere, never whether they survive a year of use.
3. **The v1 fix created the surface.** Multi-track landed 2026-09-08 and brought three NEXT ACTION sections plus a Shared block. The 92KB lives almost entirely in structures that audit introduced — which were empty, and therefore looked fine, on the day they shipped.

**Standing consequence:** a structural change is the moment to schedule the next measurement, and the measurement is of the assembled payload.

---

## What the evidence says

The v2 shape is not invented. Where an established answer exists, v2 uses it.

### Manifest plus fetch-on-demand is the reference implementation

Claude Code's own auto-memory system is exactly this pattern: `MEMORY.md` is an index auto-loaded every session, **hard-capped at the first 200 lines or 25KB, whichever comes first**, with content past the cap silently not loaded; the topic files it points at are **not** loaded at startup and are read on demand. Claude Code's Skills do the same — a catalog entry capped at **1,536 characters**, the full body loaded only on trigger, and a further tier that keeps a skill out of the catalog entirely until called by name.

Anthropic's stated recommendation is a **hybrid**, not pure just-in-time: load some data up front for speed and predictability, let the agent fetch the rest, because runtime exploration is slower.

> Sources: Claude Code docs, *How Claude remembers your project* and *Skills* / *Explore the context window* (fetched 2026-09-20); Anthropic, *Effective context engineering for AI agents* (2025-09-29).

### One level of routing, never two

A July 2026 controlled study of progressive disclosure found that one level of routing beats reading raw documents once a corpus is too large to browse, but **a second, deeper routing level "never helps and sometimes breaks accuracy outright."**

v1 had a three-hop chain: `CURRENT_STATE` cites a ledger ID → the item is capped at 600 characters → the item points at `docs/notes/<ID>.md` for the analysis. v2 flattens it to **manifest line → whole item**.

This is also what removes the data-loss risk from capping. The 600-character cap and the notes-file indirection existed only to protect the injection. Once the injection is a manifest, they have no job, and the item can stay whole where it was written.

> Source: *Is Progressive Disclosure All You Need for Long-Context Agents?*, arXiv:2607.17598 (2026-07-20).

### Derived context cannot go stale

Aider's repo map is the only surveyed tool structurally incapable of staleness, because it is **computed per request** rather than maintained: tree-sitter extracts symbols, a PageRank-style graph ranks them, and a binary search fits the result to a token budget (default 1k), **dropping** the lowest-ranked entries rather than summarizing them.

v2 takes two things from this. **Derive what can be derived** — build status from the last check run, version from git, what-changed from the commits since the last wrap; a derived line cannot drift. And **fit a budget by ranking**, with one adaptation: Aider drops what does not fit, but a ledger item that vanishes is an absence, and absences produce no signal. So v2 ranks for **depth, not presence** — the manifest is always complete, ranking only decides which items also get full text.

> Sources: aider docs, *Repository map*; `aider/repomap.py` (read directly, 2026-09).

### The same architecture fails the same way for everyone

Cline's "Memory Bank" is the community pattern closest to v1: six markdown files read **in full, every task**, with no size, staleness, or archiving rule anywhere in its documentation. A user report on the project's own discussion board describes reaching *"around 300,000 tokens"* after roughly five iterations. The ecosystem's answer was a third-party MCP server bolted on to add a 28-day TTL and re-verify entries against current code.

This matters for morale as much as design: the accumulation is what the architecture does, not a personal discipline failure.

> Source: cline/cline GitHub Discussion #2979 (community report, no maintainer reply — treat as unresolved complaint, not acknowledged behaviour).

### The handoff has a validated structure; use it

**I-PASS** is the strongest evidence base in the handover literature: across 10,740 admissions at 9 hospitals, a **23% reduction in medical errors** (24.5 → 18.8 per 100 admissions, p<0.001) and a **30% reduction in preventable adverse events** (4.7 → 3.3, p<0.001), **with no significant change in handoff duration**. Structure did not cost time.

Its five elements were chosen because pilot observers found these were the ones most often *missing*: illness severity, contingency planning, and receiver read-back.

| I-PASS | v2 handoff |
|---|---|
| **I**llness severity | Build status — one word, first, not buried |
| **P**atient summary | What changed — **delta only** |
| **A**ction list | Owned items with done-conditions — the ledger, cited by ID, never restated |
| **S**ituation awareness + contingency | **"If X, then Y"** — new in v2 |
| **S**ynthesis by receiver | Read-back — new in v2 |

Aviation and nuclear converge on the same shape and add one element: an **explicit acceptance act**. FAA position-relief briefing and a docketed nuclear shift-turnover procedure both require self-brief from persisted state → brief scoped to the delta and anomalies → explicit acceptance ("position responsibility has been assumed"; initialing the log after read-back) → a post-handoff verification pass. Both treat completeness as **shared between outgoing and incoming**, not the outgoing party's job alone.

> Sources: Starmer et al., *Changes in Medical Errors after Implementation of a Handoff Program*, NEJM 2014;371(19):1803–1812; Starmer et al., *I-PASS, a Mnemonic to Standardize Verbal Handoffs*, Pediatrics 2012;129(2):201–204; FAA Order JO 7110.65 App. A; NRC-docketed Diablo Canyon turnover procedure.

### Long narrative causes omissions

A 2026 systematic review and meta-analysis of nursing handovers (6 studies, 1,590 cases) found errors in roughly **88% of observed handoffs**, with **information omission the most prevalent category**, and named *"excessive non-essential information"* and lengthy duration among the leading contributing factors.

Accumulated narrative is not merely expensive. It causes the thing the handoff exists to prevent.

### Copy-forward staleness is a measured hazard class

This is the evidence for the problem that started the audit — a line in `CURRENT_STATE` still saying two items were pending when both had been struck in the ledger eight days earlier.

Medicine has studied this for two decades. 66–90% of clinicians copy/paste routinely. In VA charts, copied exam findings persisted a **median of 56 days** past the original note. Among cases where copying had occurred, copy/paste mistakes **contributed to 35.7% of the diagnostic errors** identified. Documented case reports include a cardiac diagnosis carried forward across 12 visits over two years, ending in the patient's death.

There is a companion finding on why stale content survives review: diagnosis momentum, anchoring, and premature closure mean that **once something is written into a handoff it tends to be inherited and reinforced rather than re-verified**.

On the live project, 146 ledger IDs were cited in `CURRENT_STATE.md` and **65 of them were already struck** — 45% of every ID reference in the file. Copy-through-by-default is the default, and it is a hazard class.

> Sources: ECRI Institute, *Copy/Paste: Prevalence, Problems, and Best Practices* (2015, systematic review of 51 studies); Thielke et al. 2006; Singh et al. 2013; Frye et al., *Cognitive Errors and Risks Associated with Provider Handoffs*, Cureus 2018.

### A template alone changes nothing

A randomized trial gave nurses a structured SBAR form for after-hours physician calls. It **did not improve** the content communicated, and trended toward *fewer* background details.

This is the most important caution in the whole evidence set, and it is why v2 is not a document redesign. **Every element below has a script behind it or it does not ship.** Structure without enforcement is inert — which is the same conclusion the v1 measurements reached independently.

> Source: Joffe et al., *Evaluation of a Problem-Specific SBAR Tool*, Jt Comm J Qual Patient Saf 2013;39(11):495–501.

---

## The v2 design

### The injection contract

The `SessionStart` hook emits a **budgeted payload** with a stated target and a printed actual:

| Part | Budget | Content |
|---|---|---|
| App state | ~2.5KB | `CURRENT_STATE.md` in full — it is small by construction |
| Ledger manifest | ~10KB | One line per open item, all of them, grouped by track |
| Gating items | ≤ 1,200 each, ≤ 4 per NEXT ACTION section | Capped full text of the items each track's NEXT ACTION cites |
| Spine | ~4.5KB | `ROADMAP.md` status table |
| Handoff | ~2KB | **Your track's last entry only** |
| Directive | ~3KB | Track gate, cross-check, acceptance — in part 1 |
| **Total target** | **≤ 25KB** | matching Claude Code's own `MEMORY.md` ceiling |
| **Delivery** | **≤ 9,000 chars per part, 8 parts wired** | Claude Code caps one hook string at 10,000; the payload travels as labelled parts (see below) |

The total is **measured and printed at every session start** (part 1 carries the size line). That number is the guard; the per-part budgets are hints. If the total is over, the hook says so, and `/end` names the largest contributor.

### Found after shipping: the delivery cap (2026-10-19)

The budget above was set against the `MEMORY.md` ceiling. The channel it travels through has a lower one: **Claude Code caps every hook string — `additionalContext`, `systemMessage`, plain stdout — at 10,000 characters, measured per string, and replaces anything longer with a 2,000-character preview plus the path of a file it does not ask the model to read.** For a month every session start on the live project delivered that preview; 7 of 38 sessions read the file, the rest worked from the first 2,000 characters, which were the sync line and the top of CURRENT_STATE. The directive, the manifest and the handoff entries were at the end.

The fix keeps the budget and changes the delivery. Each string is measured on its own, so `settings.json` wires the hook eight times with `--part 1..8`. Invocation 1 builds the whole payload, packs whole sections into slices under `payload.part_chars` (9,000, leaving room for the header), writes them to a per-session cache and emits slice 1 with the directive and the size line; the others wait for the cache and emit their slice, so a "behind origin" refusal is one part and the rest emit nothing. Every part is labelled "part n of m" because the harness gives no ordering guarantee. A payload needing more parts than entries says so in the last part it can reach — an absence would produce no signal — and `check-payload-budget.py` fails on it. The ceiling (72,000) is a safety net; the budget is still 25,000, and the budget is what gets enforced at `/end`.

Two smaller findings from the same audit landed with it: the manifest line is now `ID →tag (date) TITLE` (cutting the raw first line at 110 chars landed inside the provenance parenthetical on 44 of 89 items), and gating is taken per NEXT ACTION section (taken across the document, all five expansions went to the first track).

### Found after shipping: nothing enforced it, and every session carried every track (2026-11-12)

Three weeks after the delivery fix, the live five-track project's payload was 76,787 characters — 307% of the budget — in 10 parts of 10 wired. Read from its session logs and history:

- **The budget was a report.** Every wrap printed "over budget". The payload went 53,000 → 63,000 → 77,000. When it needed a 9th part the wrap hand-trimmed one document at 5am until it fit in 8; within days the wiring was raised to 9, then 10. "Never raise the budget" held on paper while the deliverable ceiling was raised twice.
- **The payload had no notion of who was reading.** A marketing session loaded the desktop, Android, iOS and Steam tracks' next actions (11,900 characters of five), all five newest handoff entries (13,800) and a manifest of all 123 open items (30,300), of which 22 were tagged for it.
- **The ledger's mint rate beat its close rate.** 11 to 22 new IDs a week against "the two oldest stale items per wrap"; the count had not been under 76 since early September against a soft target of 30. Eleven open items were lesson write-up reminders that `/end` Step 1f itself told the session to put there; about twenty were waiting on the user's ruling and looked like work.

The fix, and why each part is shaped the way it is:

- **Load by track.** The hook cannot know the track (it is in the user's first message), so it injects only the core — about 5,000 characters, one part — and the session runs `session-start-context.py --track <name>` once the track is known. The output is not a hook string, so the 10,000 cap does not apply; it is paged at 24,000 so one tool result carries a whole page. This is a second step that depends on the model, which the 2026-10-19 finding warns about ("7 of 38 read the file") — the difference is that there the model was handed a preview with no instruction, and here the directive requires the command and the cross-check cannot be done without its output. Rejected: guessing the track from the first prompt in a `UserPromptSubmit` hook (aliases like "site", "deck" and "posts" are ordinary words, and a wrong guess loads the wrong track silently).
- **Presence is proved, not assumed.** A scoped view can hide an item from everyone. The budget check reads the ledger's open IDs independently and fails when one is loaded by no track.
- **A gate with a ratchet.** A hard gate at the budget would have locked a 300%-over project out of wrapping on day one, and the response to that is always to remove the gate. So an over-budget payload gets a ceiling at its size on the day of adoption, 500 to 1,000 characters above it, and the ceiling only moves down. Adoption is recorded by the presence of the `ceiling_chars` key, which is what makes `--init-ceiling` a one-time act rather than a way past the gate.
- **The gate is the net-zero rule.** A separate cap on the open-item count would be a second number to keep honest; a ledger title costs about 250 characters of the payload, so the ceiling already limits it.
- **Lessons and rulings are sorted by kind, not by a new ID scheme.** Lessons leave the ledger for a file that is never loaded. Pending rulings stay on the ledger — they are open loops — but carry `DECIDE:` in the title, which costs nothing to adopt and lets the start report put them in front of the one person who can close them.

Measured on a copy of the live project's documents: 76,787 → 34,500–43,100 per track at adoption (the remainder is 15,000 characters of shared state every track loads and 42 items tagged `→all`, which is a triage sitting, not a script), single-track and v1 payloads byte-identical to before.

### Found after shipping: a ceiling holds, nothing shrinks (2026-11-18)

Six days after adoption every track of the live project sat just under its ceiling — 34,975 to 43,340 characters, 140–173% of the budget — and the user asked again for it to be "fixed for good". The 2026-11-12 note above called the remainder "a triage sitting, not a script". That was the mistake: a sitting is what this protocol has learned never happens. What was left had a cause each, and none had an exit:

- **The shared block only grew.** Everything in CURRENT_STATE outside the NEXT ACTION sections was loaded by every track (15,600–18,500 characters). Each wrap added a fact everyone "should know"; none removed one, because a track may not edit lines another track wrote. 4,000 of those characters were Build status and Shipped rows that each concern one track.
- **`→all` was the default for anything on a shared path.** 42 of 122 open items, most of them a server warning or an advisory nobody owned, each in all five payloads.
- **Most open items were waiting, not work.** Two tracks had been locked behind a third since 2026-10-02; their items stayed open and every session loaded their titles.

The fix, and why each part is shaped the way it is:

- **A tag on the bullet, the ledger's grammar.** `- →android …` scopes a CURRENT_STATE bullet exactly as `→android` scopes a ledger item, read by the same function (`protocol_config.resolve_tags`), failing open the same way. Rejected: guessing a bullet's track from its first word ("**iOS is the next frontier; desktop and Android are LOCKED**" starts with a track name and is a ruling for the other two); per-track `###` subsections (a document reshape for every project, where a tag is one word per line).
- **A cap with a script, not an age limit alone.** Age alone is not a bound: thirty days of facts can be any size. The cap (5,000 for the untagged bullets) is a bound, and the script that enforces it decides by a mechanical test — the newest date in the bullet, so a fact a session re-confirms with today's stamp stays — which is what lets it move another track's line without any track judging another's. Strictly by age: the first bullet that does not fit and everything older moves, so the cut is explainable in one sentence. Undated bullets count as oldest (the rule already said to stamp them); dates in the future are ignored (a deadline is not when the fact was written). Exempt from the cap, never counted or moved: blocker sections (a live blocker must never age out of view) and Shipped / Build status (`state.never_move`). The first draft counted and moved those too; the review found that age-ordering takes exactly the rows that are old because they are *stable* — "Desktop 1.8.0 LIVE", "iOS — nothing shipped" — and would have removed every track's current status from every session, its own included, at whichever wrap first ran the script. Those sections hold one row per track, rewritten in place; they do not accumulate, and the tag is what scopes them.
- **The archive is never loaded.** One line in the loaded state points at it. Re-adding a title list there would have rebuilt the growth.
- **One owner, enforced at the flow, not the stock.** The gate compares the ledger with its state at the wrapping track's own last wrap (its last `Session (<track>)` commit) and stops on an item newly tagged for every track — only for that track's own prefix, because the shared working tree can hold another live session's uncommitted line, and a wrap must not stop for someone else's work. The baseline is per track because of that same shared tree: against "the last wrap of any track", a line this track had not committed yet was swept into another track's wrap commit and was no longer new (found in review). A track's very first wrap has no such commit and falls back to the last handoff commit — the one remaining leak. Writing every track's name is allowed: the cost is the same, but it is a decision rather than a default.
- **Parked, not hidden.** A parked item is counted by the event it waits on in every session that would have loaded it, so the event stays in view and the session that sees it happen can unpark the group. Two fail-opens: a parked item the NEXT ACTION cites is listed and expanded; a parked `DECIDE:` item is still listed with the user's calls. Parking without an event stops the wrap. The presence proof still covers every `[ ]` item; a `[~]` item is deliberately unloaded and counted instead.
- **One parser for three readers.** The start hook (what a track loads), `state-archive.py` (what may move) and the gate (how big the block is) all read CURRENT_STATE through `protocol_config.state_segments`; three definitions of "a bullet" would drift (the KB's `duplicate-classifiers-diverge.md`).
- **Known limit: the cap sees top-level bullets only.** Table rows and paragraphs in the shared sections are neither counted nor moved, and a table row cannot carry a track tag. That is the template's own skeleton shape (Shipped is a table) and BuddySystem's (2,356 characters, nowhere near a problem). The per-track ceiling still bounds them; if a project's shared block grows as a table, the fix is to write those rows as stamped bullets, not to teach the script tables.

Measured on a copy of the live project's 2026-11-18 documents: every track's `--track` output (Checkpoint's five, BuddySystem's three) and five single-track projects' hook output byte-identical to the previous template while no document uses the new syntax. With simulated dispositions (10 rows tagged, 15 Shared services bullets archived, 38 `→all` items given an owner, 31 items parked until the iOS prototype works): 43,340 / 41,835 / 34,975 / 35,734 / 40,944 → 32,667 / 30,396 / 22,629 / 23,693 / 28,275. Each new gate rule was made to fail once on that copy (a new `→all` item, an unresolvable tag, a parked item with no event, a shared block pushed over its cap) and to pass on the corrected state, and to stay quiet when the offending line was another track's.

**What the independent review caught before it shipped** (nine findings, all fixed, each with a regression case): the status-of-record rows above; the cross-track sweep above; a tagged bullet swallowing the lines after it that Markdown renders as separate blocks (a numbered line, a quote, a table row, a rule) and so hiding them from every other track — continuation is now only indented lines and plain lazy lines; a heading that opens an HTML comment no longer being read as a heading, and a fence inside a bullet flipping the document's fence parity, either of which handed one track's NEXT ACTION to another; a substring-based conservation check refusing a legitimate move; parked items vanishing silently on v1 (they stay listed there); `--park` unable to give an already-parked item its missing event, refusing during `/end` because the ledger is always dirty then, and writing the note after nested children where the hook could not see it (the note now goes right under the ID line); and `/end`'s staging list missing the archive, which would have committed the removal without the copy.

### Found after shipping: the rules loaded everywhere — and, on one machine, nowhere (2026-11-18, later)

The trim earlier that day put PROTOCOL.md at 28,796 bytes and said every session paid for it. The next question was who those sessions were. `~/.claude/CLAUDE.md` loads into every session on a machine, in every repo, and into most subagents ("Explore and Plan start without your CLAUDE.md files"; other subagents load them — code.claude.com/docs/en/sub-agents). On the machine it was examined on there are 55 project folders: 14 on the protocol, 5 running their own root `PROTOCOL.md` (where the global file told the session to ignore it), and 36 with no protocol.

**Then the measurement contradicted the premise.** Asked without tools, a `claude -p` session listed `~/.claude/CLAUDE.md` as its only memory file and could quote neither imported file. The install wrote `@C:/Users/…/Vibe Projects/Knowledge Base/…/WORK_STYLE.md`, and Claude Code ends an import path at the first unescaped space and skips a path it cannot open, without a word. With the spaces escaped (`Vibe\ Projects`), the same session quoted both files. So on that machine, from the global layer's first day (2026-09-08) until this fix, no session had the work style or the protocol from the global install; sessions followed the protocol through the start hook's directive, `/start`, `/end` and the project files. `install-global.py --check` and the start hook's install check both compared text, so both said OK throughout: lesson #10, in the check of the rules themselves. Fixed: the install escapes spaces, and the start hook names any install line that loads nothing (`protocol_config.unfollowable_global_imports`, which reads the path the way Claude Code does). On that machine the change therefore adds context rather than removing it: the work style and the entry (12,609 bytes) in every session and the rules (27,698) in a protocol session, all of which every rule here assumed was already there. On a machine whose clone path has no space, it is the saving it was meant to be: 27,698 bytes of rules out of every session outside a protocol project and 3,293 of entry in, about 24,405 net.

**Making the rules load only in some repos.** From Claude Code's documentation (code.claude.com/docs/en/memory, /hooks):
- There is no import conditioned on the repo. User-level files (`~/.claude/CLAUDE.md`, `~/.claude/rules/`) load everywhere; `paths:` frontmatter matches files Claude reads, and loads only when it reads one, which is too late for rules that govern the first command; `claudeMdExcludes` only excludes.
- A project file that imports from outside the repo (it would have to, since the KB path differs per machine) shows "an approval dialog listing the files" the first time, per project, and "If you decline, the imports stay disabled and the dialog doesn't appear again." That means fourteen projects on two machines, twenty-eight dialogs, and one wrong click leaves a project with no rules and no signal. Rejected.
- The start hook is the one channel that depends on the repo, and the template already uses it for the state docs, with the 10,000-character string cap solved by parts.

So the global install imports `PROTOCOL_ENTRY.md`, names `PROTOCOL.md` in a fenced code block, and a protocol project's hook delivers the file as four slices (`protocol-rules.py`). Each choice, and why:
- **The path line is unchanged, only fenced.** Thirteen of the fourteen protocol projects run scripts that find the KB with the regex `^@…global/PROTOCOL\.md$` over `~/.claude/CLAUDE.md`; fenced, the line keeps them working with no sync. Renaming the rules file instead would have broken that, and every "PROTOCOL.md → <section>" citation in the projects' own docs. That a fenced line is not imported was measured, not assumed: under `~/.claude/` a no-space import loaded, and the same line fenced did not. Files under Claude Code's own temp folder never loaded, fenced or not, so a test fixture there proves nothing.
- **One sentence of fallback covers every gap.** "If they are not in your context, read PROTOCOL.md whole before anything else": a project not yet synced, a hook that did not fire, a session resumed from before the change.
- **The slices are stateless and cut at paragraphs.** Each invocation reads the file and emits slice N, with no cache, because there is nothing to agree on. Packing whole sections needed five slices for 27,339 characters, because one long section left a slice half empty; packing paragraphs, with each heading glued to the paragraph after it, needs four.
- **They are sent at startup, `/clear` and compaction, not on resume.** Compaction is where CLAUDE.md used to bring them back by itself, and a resumed conversation still holds them.
- **They stay outside the payload budget, as before.** The rules are a fixed cost no project can shrink, with their own ceiling. Counted, they would have put every project over budget with no contributor it could act on. Part 1's header prints their size.
- **A loading import is detected, not doubled.** An install from before this change, on a path with no space, does import the file; the hook sees that and sends one line instead of a second copy. On a path with a space it never loaded, so the hook delivers.
- **Found while building it:** `session-start-context.py` counted every SessionStart command containing `--part` as one of its own slots. Wiring the rules as `--part` would have announced 12 slots for an 8-slot payload, and parts 9–12 would have gone nowhere with no notice: the delivery-cap failure of 2026-10-19 again. The counter now counts only its own entries, and the rules use `--slice`.

### The four documents

Same four as v1. Each does exactly one job.

**`docs/CURRENT_STATE.md` — the state of the app.** Not the state of the session.

> If we are on 1.0.1, what does that entail?

- Version and what is shipped where (per track)
- Build status: working / broken / not yet tested, what was verified, on what, when
- Deploy state of shared services — server version, migration number
- **NEXT ACTION**, one line per track
- Active blockers

No session narrative. No "what the last session did." No "things to watch." No restating a ledger item's status — cite the ID. Derived fields are generated at `/end`, not typed.

**`docs/SESSION_LEDGER.md` — open loops.** Unchanged in content rules, with three changes:

- **No character cap on an item.** Items stay whole. The 600-char cap and the `docs/notes/<ID>.md` indirection are gone.
- **The first line is a self-contained title.** The manifest is built from it, so it has to stand alone. Everything after is body.
- **Closed lines move, they never delete.** Pruning appends to a closed-items file. An ID that escaped into a commit subject or a handoff entry must stay resolvable forever.

**`docs/HANDOFF_LOG.md` — the handoff, in I-PASS shape.** One entry per session, append-only, and **only the last entry per track is ever injected** — which is what lets it be as long as it needs to be. No 300-character cap.

```
## YYYY-MM-DD HH:MM | <track> | <area>
**Status:** green | yellow | red — <what was verified, on what>
**Changed:** <delta only — not a re-summary of the project>
**Next:** <the first move, with enough context to make it>
**If it fails:** <the contingency — what to try, or what it means>
**Confirm:** <the one thing the next session must restate before starting>
```

The last two lines are new, and they are the two elements the handover literature says are most often missing.

**`docs/CODEBASE_INDEX.md` — unchanged.** Never injected, read on demand. It already works the way v2 wants everything to work.

### Session start gains an acceptance step

v1's cross-check compares documents against each other. Stale documents agree with each other perfectly, so that check cannot detect staleness — it can only detect disagreement.

v2 adds the receiver's half: **restate the NEXT ACTION in your own words, and name what would make it wrong.** That is the read-back, and it converts the start report from a summary into an acceptance. Completeness becomes shared: if the handoff cannot support a restatement, `/start` says the handoff was insufficient, and that is a recorded signal rather than a silent shrug.

### Scripts

| Script | Status | Job |
|---|---|---|
| `session-start-context.py` | modified | Render the manifest; inject one handoff entry; **measure and print the payload** |
| `check-payload-budget.py` | **new** | The aggregate guard. Reads the files, reports per-part and total, exits non-zero over budget |
| `check-ledger-refs.py` | **new** | The copy-forward guard. Every ledger ID cited in `CURRENT_STATE.md` / `ROADMAP.md` classified open / struck / not-in-ledger |
| `end-derive.py` | **new** | The facts git can prove: commits since the last wrap, files touched grouped by track ownership. Does NOT derive build status — that is Step 0c's result, and inferring it would be unearned confidence |
| `ledger-archive.py` | **new** | Moves closed lines to `SESSION_LEDGER_CLOSED.md`. Dry run by default; refuses a dirty ledger; balances its line count before writing. `--park`/`--unpark`/`--parked` since 2026-11-18, and `--retag IDS --to TRACKS` the same day (Checkpoint's cleanup needed a one-off script for its 35 `→all` items; track names are checked strictly, since a typo read fail-open would send an item to every track) |
| `ledger_items.py` | **new (2026-11-18)** | The in-place half of `ledger-archive.py`, split out the day `--retag` took that file to 566 lines: `--park`/`--unpark`/`--parked`/`--retag` edit named items where they stand and run on a ledger with uncommitted changes, while the moves refuse one and balance their line count. The CLI did not change. The same day `check-template-drift.py --sync` learned to hand over to a fresh process when `protocol_config.py` (which lists the managed files) was synced, not only when it was itself: without that, a one-run sync never brought this file across. |
| `state-archive.py` | **new (2026-11-18)** | Multi-track: keeps CURRENT_STATE's untagged shared bullets under `state.shared_max_chars` by moving the oldest to `CURRENT_STATE_ARCHIVE.md`. Dry run by default; refuses to write unless the moved text is in the archive and gone from the state file, line for line |
| `protocol-rules.py` | **new (2026-11-18)** | SessionStart: delivers the KB's `global/PROTOCOL.md` as slices (`--slice N`, four wired) at startup, `/clear` and compaction; `--check` sizes the file against the wiring and the 10,000-character cap. Silent outside a protocol project, without an install and on resume; one line instead of a second copy when the machine's install still imports the file by a path Claude Code can follow |
| `migrate-docs-v2.py` | **new** | One-time content migration, writes `.new` files beside the originals |
| everything else | unchanged | |

**`check-ledger-refs.py` design constraints**, all earned:

- Match **only declared ID prefixes** from `protocol.json` → `tracks`, plus legacy `L`. Verified against the live file: a generic pattern also catches `BUG-79` and `AVX-512`.
- **Three-way classification.** Open / struck / absent. On the live project 51 of 72 spine IDs are absent because they were pruned, and almost all are legitimate history. Only *struck* is actionable.
- **Report, never block.** A closed ID cited as history is correct.
- **Multi-track scoping.** A stale ID in another track's section cannot be edited by this session — it gets a ledger line tagged for the owner.
- **Anchor the match.** v1's `track-new-file.py` decides "already indexed" with a bare substring test, so 68 paths mentioned only inside other rows' descriptions would never be queued. Its sibling `validate-index.py` anchors correctly. Same lesson, one script over, never applied.

### Configuration

New keys in `.claude/protocol.json`:

```jsonc
"protocol_version": 2,          // which doc shape this project is on
"payload": {
  "target_chars": 25000,        // total injection budget
  "warn_over": 1.0,             // report when the total exceeds target × this
  "manifest_title_chars": 110,  // how much of an item's TITLE the manifest line shows
  "max_gating_items": 4,        // items expanded per NEXT ACTION section
  "gating_item_max_chars": 1200,// cap on one expansion's injected text
  "part_chars": 9000,           // one delivered part (harness caps a string at 10,000)
  "part_wait_seconds": 45       // parts 2..N wait this long for part 1's cache
}
```

Per track, optionally: `"check_command"` inside the track's `tracks` entry (`""` = that track runs no check), and `index_skip_suffixes` beside `index_skip_prefixes` for file types the index hook should never queue (binaries and media are built in).

Removed: `ledger.item_max_chars`, `ledger.prune_closed_after_days` (becomes `ledger.move_closed_after_days`).

---

## Validating this without fooling ourselves

The KB's own lesson: *"a probe only carries information if it can come back RED,"* and every assertion of the form "no element of S violates P" passes vacuously when S is empty.

**Every new check is validated against the live project's real files, never against `project/` in this template.** The template's state docs are 48, 56 and 11 lines of placeholders — any growth or staleness check validated there goes green forever by construction. Each check is made to fail on purpose once before it is trusted.

The companion trap: a check that can return a false all-clear is worse than no check, because it converts an open question into unearned confidence.

---

## The protocol's evidence, in full

`global/PROTOCOL.md` was imported into every session on every machine, in every project, protocol or not (or so every rule assumed; see "Found after shipping: the rules loaded everywhere — and, on one machine, nowhere"). On 2026-11-18 it was 38,396 bytes — more than the 25,000-character start budget it enforces on projects. It was cut to the rules a session must apply without having run a command (28,796 bytes; an independent review then restored six conditions the first cut had dropped), and its own ceiling now only moves down. Nothing was dropped: every paragraph that left it, or was shortened there, is below **verbatim**, under the heading it had in PROTOCOL.md. The rules in PROTOCOL.md win where the two differ; this is the evidence and the detail behind them.

### PROTOCOL.md → Session Protocol (global)

This file is the **single source of truth** for how sessions start, run, and end. It is imported from `~/.claude/CLAUDE.md` on every machine (see "Layering") and is never copied into a project. The step-by-step procedures live in the `/start` and `/end` commands; this file holds the rules and the reasons.

### PROTOCOL.md → Why this exists

Every rule here traces to a measured failure on a real project:

1. **The codebase index drifted silently** because updating it relied on discipline at the worst moment (end of session, context full), and its one escape hatch ("skip if no major changes") was taken even when major changes existed. → Enforced by a hook + a mandatory `/end` gate. General lesson: a protocol step with a discretionary skip clause is not a step.
2. **Overlapping protocol documents drifted apart.** → One protocol, one copy, imported everywhere.
3. **Heavy end-session ceremony got skipped.** → Automation does the reading; the human-visible part is a 4-line report.
4. **End-of-session recall lost facts** (a passed test vanished from a wrap; shipped work sat listed as open; the same work was recorded twice). → The ledger is written at the moment of the event, and post-wrap work gets a delta-only mini-wrap.
5. **Two concurrent sessions collided** (seven ID-collision repair commits in one month; the other session's files staged by accident). → Parallel tracks are declared, IDs are prefixed per track, ownership is explicit.
6. **The ledger grew into what it was meant to prevent** (99 open items averaging 2,500 characters, ~250KB injected at every session start). → Size caps and truncation at injection.
7. **Capping the ledger just moved the mass.** Twelve days after those caps landed, `CURRENT_STATE.md` had gone from 5,968 characters to 92,900 and session start was injecting 163,478 — five times a normal full startup payload. A per-contributor cap relocates bloat; it does not remove it. → One budget on the **assembled payload**, measured and printed every session; per-document caps demoted to hints; a manifest instead of full text. General lesson: measure the total the consumer receives, not the inputs feeding it.
8. **A stale document cannot be caught by comparing it to other documents.** 146 ledger IDs were cited in one CURRENT_STATE and 65 were already struck; copy-through is the default editing action and nothing re-verified it. The cross-check could not see it, because stale docs agree with each other perfectly. → `check-ledger-refs.py`, plus a receiver read-back at start.
9. **The budget sat above the harness's delivery cap for a month.** Claude Code caps one hook string at 10,000 characters and replaces anything longer with a 2,000-character preview plus a file path it does not ask the model to read; the 25,000 budget was set against the `MEMORY.md` ceiling, not against that. 38 consecutive session starts on the live project delivered a preview of a 48,000-character payload, and 7 of them read the file. Nothing measured delivery, so nothing noticed. → The hook emits the payload in labelled parts, each under the cap, and the budget checker fails on an undeliverable payload. General lesson: a budget is only as real as the channel it travels through — measure what arrives, not only what is sent.
10. **The budget was reported, never enforced, and every session carried every track.** For seven weeks each wrap on the live five-track project printed "over budget"; the payload went from 53,000 to 77,000 characters, and when it outgrew the 8 wired parts the wiring was raised to 9, then 10. A marketing session loaded four other tracks' next actions, handoffs and ledger items; 11 of 124 open ledger items were lesson write-up reminders and about 20 were waiting on the user, indistinguishable from work. → A multi-track session loads **its own track only**; the budget check is a **gate** at `/end` with a ceiling that only moves down; lessons queue in their own file; items waiting on the user are marked `DECIDE:`. General lesson: a check that cannot fail is a notice.
11. **A ceiling stops growth; it does not make anything shrink.** A week after the gate, every track of that project sat just under its ceiling at 140–173% of budget. What every track loaded had no way out: CURRENT_STATE's shared block (15,600–18,500 characters) only ever gained lines, because no track may prune another's; 40 of 122 open items were tagged `→all` because shared paths had no owner; and most open items waited on one ruling, loaded by every session. → One track's bullet in a shared section is tagged for it; the rest of the shared block has a cap and a script that moves its oldest facts out; items get one owner, never `→all` by default; items waiting on an event are **parked**, counted but not listed. General lesson: anything every reader pays for needs an exit, or it only accumulates.

### PROTOCOL.md → Layering — global vs project

| Layer | Lives in | Loaded | Holds |
|---|---|---|---|
| **Global work style** | `<KB>/claude-project-template/global/WORK_STYLE.md` (+ `_DETAIL`) | Every session on this machine, via `~/.claude/CLAUDE.md` import | How the user works with Claude, in any app |
| **Global protocol** | this file | Every session | Session lifecycle, ledger, tracks, hooks |
| **Global commands** | `~/.claude/commands/start.md`, `end.md` (copied by `install-global.py`) | On `/start`, `/end` | The step lists |
| **Project file** | `<repo>/CLAUDE.md` | Every session in that repo | What is different about THIS app: identity, stack, layout, project rules, explicit overrides |
| **Project settings** | `<repo>/.claude/protocol.json` | Read by the scripts | Check command, push policy, skip paths, ledger caps, tracks |
| **Enforcement** | `<repo>/.claude/scripts/`, `settings.json`, `agents/` | Hooks | Byte-identical across projects; checked against the template |

### PROTOCOL.md → Files this protocol manages

No per-session handoff snapshot files: past projects accumulated 30+ and nobody read past the newest.

**Closed ledger lines move; they are never deleted.** An ID that escaped into a commit subject, a handoff entry or a spine cell can never be reclaimed, only aliased — deleting its line leaves every one of those pointing at nothing. On one project, pruning left 51 of 72 spine IDs unresolvable.

### PROTOCOL.md → The injection budget — the one number that stays true

**Every session start injects a payload, and that payload has a budget: `payload.target_chars`, default 25,000** (the ceiling Claude Code puts on its own auto-loaded `MEMORY.md`). The hook measures it, prints the size in part 1, and `check-payload-budget.py` reports it.

**Delivery is a separate, harder constraint.** Claude Code caps one hook string at 10,000 characters; anything longer reaches the model as a 2,000-character preview and a file path it is not asked to read. So the hook emits the payload as **parts**: `.claude/settings.json` wires `session-start-context.py --part 1` … `--part 8`, each part stays under `payload.part_chars` (9,000), and every part is labelled "part n of m" because they arrive in any order. Part 1 carries the directive and the payload size line; the others wait for part 1's cache so all of them reflect one fetch and one decision. The deliverable ceiling (entries × `part_chars`) is a safety net, not a budget — `check-payload-budget.py` fails when a part is over the cap or more parts are needed than entries are wired, and the budget stays 25,000. After a compaction, only a slim rules reminder is re-injected (`compact` matcher): the project `CLAUDE.md` comes back by itself, the state docs do not.

Every other cap here measures ONE input — an item, a cell, a file. Only this one measures what the model actually receives, and that is the only number that stays honest when the mass moves from one document to another. It moved once already: the 2026-09-08 ledger caps worked, the ledger fell from 397KB to 259KB, and twelve days later `CURRENT_STATE.md` had gone from 5,968 characters to 92,900 and the injection was 163,478 — about five times a normal full Claude Code startup payload. Nobody saw it, because the metric being watched had improved.

**When the budget is exceeded, shrink the contributor; never raise the budget.** The budget is what stops the next document growing into the space a capped one vacated.

**The budget is a gate, not a report.** `/end` runs `check-payload-budget.py --strict --ratchet` and a wrap that leaves a payload over its **limit** stops before the commit. The limit is the budget — or, for a payload already over the budget when the gate arrived, a **ceiling** recorded in `protocol.json` → `payload.ceiling_chars` at its size that day (`--init-ceiling`, once). The ceiling is a ratchet: every wrap that ends smaller lowers it, it is removed once the payload is inside the budget, and no script raises it. So an over-budget project is not locked out of wrapping; it is locked out of growing. A ceiling sits 500 to 1,000 characters above the payload — room for two to four ledger titles — which makes it the net-zero rule for the ledger as well: past that, a wrap that opens an item closes or routes one. Raising `target_chars` or a ceiling is the user's decision, recorded in DECISIONS.md.

**A multi-track session loads its own track, not every track's** (v2, two or more tracks). The hook cannot know the track — it is in the user's first message — so it injects only the **core**: sync result, track list, directive. Once the track is known the session runs `python .claude/scripts/session-start-context.py --track <name>`, which prints that track's NEXT ACTION section and everything in CURRENT_STATE that is not another track's NEXT ACTION, the ledger items tagged for the track, tagged `→all`, or unassigned, the spine, and the track's newest handoff entry. A session's payload is therefore what a single-track project's would be, and the budget and its limit are **per track**. An item tagged `→all` is in every track's payload — tag for the tracks that act on it, not for visibility. The budget check proves at every wrap that each open item is loaded by at least one track.

**What every track loads has an exit** (multi-track v2). Outside the NEXT ACTION sections, a bullet that is one track's state starts with its tag — `- →android **Android 1.3.0 — in review** …` — and only that track loads it. The untagged bullets, which every track loads, may total `state.shared_max_chars` (5,000); `/end` runs `state-archive.py`, which moves the oldest of them (by the newest date in each; undated counts as oldest) to `docs/CURRENT_STATE_ARCHIVE.md` until the rest fits, and the gate stops a wrap that leaves them over. A fact every track still needs goes back with today's stamp, shorter; a ruling lives in DECISIONS.md and the NEXT ACTION of the tracks it constrains. Never counted or moved: blocker sections, and Shipped / Build status (`state.never_move`) — each track's status of record, old because it is stable; its rows are tagged instead.

- **Injected:** CURRENT_STATE whole (it is small by construction) · a **manifest** of every open ledger item, one line each as `ID →tag (date) TITLE` (the provenance parenthetical is never shown — the title is) · the **full text, capped at `gating_item_max_chars`,** of the items each track's NEXT ACTION section cites (`max_gating_items` per section, so every track's citations expand) · the spine · your track's newest handoff entry · the directive.
- **Not injected, read on demand:** every other ledger item (grep its ID) · closed items · parked items (counted by the event they wait on) · older handoff entries · CODEBASE_INDEX · the lessons queue · the CURRENT_STATE archive · notes, bug and backlog docs · in a multi-track repo, the other tracks' NEXT ACTION sections, bullets, items and handoff entries.

### PROTOCOL.md → Where-are-we: one source of truth, frozen numbers

**Spine cells stay short:** a status marker, the gate holding the item open, at most a pointer. Session history goes to `HANDOFF_LOG.md`. (One cell grew to 62KB of narrative and rode into every session start; the hook now warns at 1,500 characters.)

**The spine never names next work.** What a track does next, and what gates its next release, live in CURRENT_STATE's NEXT ACTION and nowhere else; a spine cell that copies them goes stale the first time a mini-wrap changes the NEXT ACTION, because a mini-wrap does not touch the spine. (One project's start cross-check flagged spine-vs-NEXT-ACTION disagreement five sessions running, every time from this copy.)

### PROTOCOL.md → Session start

Mostly automatic: the `SessionStart` hook runs the worktree guard, checks the global rules are installed, fetches origin, and injects the state docs plus the cross-check directive — as several labelled parts, read all of them (see the injection budget). `/start` exists for when the hook did not fire. In order:

0. **Worktree/branch guard** — never work from `.claude/worktrees/`, a `claude/*` branch, or a branch listed in `protocol.json` → `protected_branches` (a fork's read-only `main`).
0.5 **Sync guard** — `git fetch` before reading any doc. Behind + clean → `git pull --ff-only`. Behind + dirty, or diverged → stop and surface. Offline → proceed, report currency as unverified. `git status` saying "up to date" without a fetch proves nothing; a stale checkout looks complete, not broken. If `upstream_ref` is set (a fork), that remote is fetched too and the drift count is **reported, never acted on** at start — catching up is a session decision at a quiet point.
0.7 **Track gate** (multi-track repos only) — know which track this session is before reading or editing anything (see "Parallel tracks").
0.8 **Load your track** (multi-track v2, when the hook's directive says the repo loads by track) — one command, `session-start-context.py --track <name>`; its output is steps 1–5's reading. Never read the state docs whole instead.
1–5. Read CURRENT_STATE (your track's NEXT ACTION), the ledger manifest, your track's newest handoff entry, the spine; run the working-tree check and the project's `audit_command` if set.
6. **CROSS-CHECK (mandatory):** NEXT ACTION vs spine CURRENT vs the handoff's "Next:" vs open gates. Contradiction → stop and surface; never pick one silently.
7. **ACCEPT (mandatory).** The cross-check compares documents against each other, and stale documents agree with each other perfectly — so it can detect disagreement and never staleness. The receiver's half closes that: **restate the NEXT ACTION in your own words, and name what would make it wrong.** If the handoff entry cannot support a restatement, say the handoff was insufficient — that is a recorded signal, not a shrug. Completeness is shared between the session that wrote the handoff and the session accepting it, which is how every mature handover protocol assigns it.
8. Report: track (if any) / where we are (name + number) / last session's result / the single NEXT ACTION **as you restate it** / open items with gates / **your calls** (the `DECIDE:` items, if any) / **sync line** stating currency / **payload size** against budget.

### PROTOCOL.md → During the session

**Feature close — the judgement half of the size/DRY rule.** The mechanical half runs at every `/end` (Step 0d: `check-file-caps.py` over the session's touched files — soft 500 flagged to the ledger, hard 800 stops the wrap, new files with a twin basename named). The judgement half runs ONCE PER FEATURE, when its ledger item closes and the shape is settled: read the feature's files for reuse, duplication and extraction (the `/simplify`-shaped questions), and put every split or dedupe on the ledger as its own line with the concept named — then do them at a quiet point, never inside the wrap. Per feature, not per session: mid-feature splits churn files the next pause is about to touch, and per-session "cleanups" are the reshuffle-for-feel audits the work style forbids. (User ruling 2026-09-17, after a repository file grew 552 → 584 through one feature with nothing gating it.)

**The ledger at the moment of the event** — the scoped exception:
- The moment work is queued or deferred ("next session", "before release", "check later", a rider, a gate) → append a `[ ]` line right then.
- The moment it resolves → strike right then: `[x]` + `→ DONE <date>: <one line>`, or `[-]` + reason.
- **Worthiness — all four must hold for a line to earn an ID:** (1) it is an open loop a future session must act on, with a concrete done-condition; (2) it is not tracked elsewhere (bugs → the bug doc, deferred features and ideas → the backlog, status → the spine, **lessons → `docs/LESSONS_QUEUE.md`**, a standing fact or a ruling already made → DECISIONS.md or CURRENT_STATE); (3) it cannot just be done now (under ~10 minutes ⇒ do it); (4) one ID per loop — sub-facts ride the parent. What fails the test is routed to where it belongs, not minted.
- **An item that waits on the user's ruling starts its title with `DECIDE:`.** It is still an open loop, but no session can close it by working. Session start lists those first, as the user's calls, and the report names them — a pending ruling buried among work items is how twenty of them sat for weeks.
- **An item no session can act on until a named event is PARKED:** `[~]` plus a line `→ PARKED <date> until <event>` (`ledger-archive.py --park <IDs> --until "<event>"` writes both). Session start counts parked items by their event instead of listing them; when the event happens, the session that sees it unparks them (`--unpark`). A parked item the NEXT ACTION cites, or a `DECIDE:` item, is still listed. Parking without an event stops the wrap: an item that waits on nothing in particular is a deletion that looks like a deferral.
- **The first line is a self-contained TITLE.** Session start injects a manifest built from first lines, so a future session decides whether to open an item from that line alone. Lead with the headline; analysis goes on continuation lines. This is the rule the whole budget rests on.
- **No cap on an item.** Items stay whole, here, forever — nothing is shortened, summarized or moved to a side file. (The old 600-char cap existed to protect the injection; the manifest protects it now. A controlled study of progressive disclosure found one routing level helps and a second *"never helps and sometimes breaks accuracy outright"* — so: manifest line → whole item, no third hop.)
- **Count (soft):** over `open_soft_max` (default 30; parked items do not count), `/end` routes, parks or closes **the two oldest stale items** — a rate, not a sitting. A level-based cap exceeded 3× for months is not a cap; two items is cheap enough that nobody wants to skip it.
- Never strike a line you merely don't recognise; never renumber; IDs are permanent.
- **Citations are provenance, not resolution.** Items record where they came from (`from D-4 Pause D`, `user mid-M-9 Pause B`) and what they wait on (`After M-35`). A cited item closing does NOT close the citing item — a child is spun out precisely so it outlives its parent. Only the done-condition closes an item.

### PROTOCOL.md → Parallel tracks — two versions of the app, two sessions, one checkout

1. **Declare your track before anything else.** From the user's first message if it names it; otherwise ask and wait. The report's first line is `Track: <name>`. Commit subjects carry it: `Session (desktop): …`, `Session followup (mobile): …`.
2. **IDs are prefixed per track and counters are independent.** Desktop mints `D-1, D-2…`, mobile `M-1, M-2…`. Two writers can append at once without colliding. Legacy unprefixed IDs stay as they are forever (frozen references). The prefix says who wrote it; a tag `→<track>` or `→all` **right after the ID** (`M-3 →desktop (2026-09-09) …`; also accepted after the date) says who acts on it. Legacy unprefixed items get that tag once, at migration, so they scope to a track without renumbering. If a collision ever happens anyway: renumber the later-referenced item and keep the alias in the surviving line.
3. **Ownership.** Edit only your track's owned paths and the shared paths. Never edit the other track's owned paths, its ledger lines, or its section of CURRENT_STATE. You may strike a line tagged for you or `→all` that you resolved (note "closed by <track>").
4. **Shared paths: one owner, and only who must act.** A shared-path change another track must ACT on (rebuild, redeploy, run a migration) gets a ledger line tagged for exactly those tracks, by name (`→desktop/ios`). A change nobody must act on is a stamped fact in CURRENT_STATE's Shared block, not an item. An open problem found on a shared path (an advisory, a warning, a shared script's bug) gets ONE owner — `protocol.json` → `shared_owner`, else the track that will fix it. New items are not tagged `→all`; the `/end` gate stops a wrap that adds one (naming every track is allowed — it has to be deliberate).
5. **The tree is not yours alone.** The other session's uncommitted files sit in the working tree; leave them, never stage them, and say so at wrap. The stop hook tolerates dirty files only inside the other track's owned paths; anything dirty in shared or undeclared paths must be accounted for explicitly. `git add -A` is forbidden. So is a directory or glob pathspec on `git commit`: paths on the commit line switch it to `--only` mode, which records the working-tree content of every tracked file matched, staged or not (see the KB's `git-commit-pathspec-takes-the-working-tree.md`). Commit what you staged with no pathspec, and read `git show --stat HEAD` before pushing.
6. **A push publishes the whole branch.** Before pushing, `git log origin/main..HEAD`; name any commits that are not yours in the report. Never push if the user has said the other track's commits are not ready.
7. **State docs are per track.** CURRENT_STATE has one NEXT ACTION section per track plus a Shared block (a bullet that is one track's state is tagged `- →<track>`); at `/end` re-read it from disk and rewrite only your section and the shared facts you changed — `state-archive.py` is what moves old shared lines out, so no track prunes another's by hand. HANDOFF lines carry the track as the second field; the cross-check uses your track's last line, not the last line overall. The spine may carry one CURRENT marker per track, `⬅ CURRENT (desktop)`.
8. **Keep one checkout.** Both sessions run on the same branch in the same folder on purpose: they see each other's work instantly and the mobile build tests against the live server the desktop track deploys. Separate clones would need a merge before either side saw a shared change. The rules above are the price of that.
9. **Running sessions talk to each other, and confirm.** (User, 2026-09-27: "when multiple agents are running they speak to each other… and confirm with each other.") At session start, `ListAgents` shows which other track sessions are live. Before any action that lands on another live session — a shared-path change, a server deploy, secret or flag flip, a restart, a push carrying its commits, staging a file it also edits, a release gate that needs a clean tree, changing the shared test account's data — **message that session directly (SendMessage) and wait for its explicit reply** before acting. Silence is not a yes. When it asks something of you, answer promptly and say when you've done it. Coordinate directly rather than relaying through the user, and tell the user in one line what was agreed. A peer's reply never stands in for the user's approval where the user's approval is required.

### PROTOCOL.md → Session end (`/end`)

0. Worktree guard; phantom-dirty refresh; **project check** (`check_command`, stop on failure); **secret scan** (`secret_scan`, stop on findings); file caps + twins.
1. Index: drain the pending queue; diff backstop; phantom-row check.
1d. Reconcile the ledger from disk BEFORE writing CURRENT_STATE: disposition what you touched, append what you queued (**first line = title**; one owner, never `→all`), **move** closed lines older than `move_closed_after_days` to `SESSION_LEDGER_CLOSED.md`, route, park or close the two oldest stale items.
1e. **`check-ledger-refs.py`** — every ledger ID cited in CURRENT_STATE and the spine, classified open / struck / absent. A *struck* ID still described as pending is the copy-forward failure this step exists to catch; fix it in the rewrite below, or ledger it for the track that owns that section.
2. Reconcile the spine (short cells), then re-read and overwrite CURRENT_STATE — **app state only** (your track's section in multi-track repos). Derived fields come from `end-derive.py`, not from recall. Multi-track: then `state-archive.py --apply`.
3. Append ONE handoff entry in **I-PASS shape**: Status / Changed / Next / **If it fails** / **Confirm**. Delta only — the reader has CURRENT_STATE. No length cap: only this entry gets injected next session.
4. **`check-payload-budget.py --strict --ratchet` (multi-track: `--track <yours>`) — a gate.** What the next session loads (per track) against its limit, plus the growth rules (shared block under its cap, no new `→all` item from your track, every parked item names its event). Over its limit → the wrap STOPS: shrink what this session added (close, park, or route by the worthiness test; move text, never delete it), rerun. Inside it → the ceiling ratchets down. Never raise the budget or a ceiling. (A project whose scripts predate the gate — the start hook reports template drift — runs the check without the flags and reports the size; the gate arrives with its template sync, `MIGRATION.md` §6d, never mid-wrap.)
5. Commit `Session: …` (with `(track)` if any); push per policy; **clean-tree guarantee** — categorise every remaining dirty path; confirm the mainline is published.
6. Report: accomplished / next / watch / open items / payload size (+ any commits pushed that were not yours).

**Between sessions:** `/clear`, new session, the hook does the rest. Do not `/start` in the session that just ran `/end`. If one small follow-up is still coming, do not `/end` yet — wrap once at the real stopping point (the mini-wrap below is for work that arrives *after* a wrap, not a licence to wrap early).

### PROTOCOL.md → Hooks and scripts (wired in the project's `.claude/settings.json`)

| Hook | Script | Does |
|---|---|---|
| `SessionStart` (`startup\|resume\|clear`), wired 8× as `--part 1..8` | `session-start-context.py` | Worktree/branch guard (`protected_branches`) → global-install check → fetch + stale refusal → upstream drift count (`upstream_ref`) → builds the directive (track gate / cross-check), tracks, CURRENT_STATE, the ledger (v2: `ID →tag (date) TITLE` manifest + capped full text of the items each NEXT ACTION section cites; v1: truncated items), spine (bloat warning), the newest handoff entry whole (v1: last 5 entry titles; per track in multi-track repos), template-drift note → **packs it into parts under 10,000 chars**: part 1 builds, prints the payload size and caches; parts 2–8 wait for the cache and emit their slice (or nothing). **Multi-track v2: the hook emits the core only (one part); the same script run as `--track <name>` prints that track's load, paged at `payload.page_chars`** |
| `SessionStart` (`compact`) | `session-start-context.py --slim` | Re-injects the standing rules after a compaction (your track and its owned paths, the ledger rule, the check command) — the state docs are not re-injected; re-read your NEXT ACTION section if the summary lost it |
| `PostToolUse` (`Write\|Edit\|Bash\|PowerShell`) | `track-new-file.py` | Queues unindexed paths (skip prefixes from `protocol.json`). Write/Edit queue the touched file; a shell call queues every untracked file in the repo afterwards, because scripts, generators, heredocs and `git mv` create files the file tools never see (24 files slipped past the old `Write\|Edit` matcher in one session) |
| `Stop` | `stop-clean-tree-check.py` | Blocks a stop only when a Session commit just landed and files this track is responsible for are still dirty |

Not hooks: `validate-index.py` (phantom rows, `/end` 1c), `scan-secrets.py` (content scan, `/end` 0c; `--history` audits everything pushable), `check-file-caps.py` (line caps + twin basenames, `/end` 0d; `--all` for the audit sitting), **`check-ledger-refs.py`** (struck IDs still cited in the state docs, `/end` 1e), **`check-payload-budget.py`** (the `/end` 4 gate: each payload vs its limit, the ratchet, delivery, and proof that every open item and every newest handoff entry is loaded — it drives `session-start-context.py --measure` so it measures the real payload, not a reconstruction of it), **`ledger-archive.py`** (moves closed lines out, `/end` 1d.4; `--lessons` moves old `kbdoc:` items to the lessons queue, once; `--park`/`--unpark`/`--parked`; `--retag <IDs> --to <track>` hands items over), **`state-archive.py`** (multi-track: moves CURRENT_STATE's oldest shared facts to its archive while the shared block is over its cap, `/end` 2), **`end-derive.py`** (the facts git can prove, `/end` 3), `check-template-drift.py` (resync — **fetches the KB clone first**, because a drift report is only as current as the copy it compares against), `statusline.py` (prompt line). All scripts are silent on failure and never edited per project — `protocol.json` carries the differences.

**Validating a check:** never against this template. Its state docs are placeholders, so any growth or staleness check run there examines an empty set and goes green forever — a probe only carries information if it can come back RED. Validate against a real project's real documents, and make the check fail on purpose once before trusting it.

### PROTOCOL.md → Why this file is short

A 300-line protocol gets skimmed. Under ~200 lines with numbered steps and one source of truth per fact gets followed. Brevity is a feature.

### Moved or reworded when the rules left `~/.claude/CLAUDE.md` (2026-11-18, later)

The paragraphs below were in `PROTOCOL.md` until it stopped loading in every session (see "Found after shipping: the rules loaded everywhere"). The "Integrate the protocol" procedure moved verbatim to `PROTOCOL_ENTRY.md`; each other one is quoted here as it read, under its PROTOCOL.md heading.

#### PROTOCOL.md → Session Protocol (global) — who it applied to, before 2026-11-18 (the rest of this header is now `PROTOCOL_ENTRY.md`)

**Applies to any repo that carries `.claude/protocol.json`.** If the repo you are in has no such file:

- It has its own `PROTOCOL.md` at the root → it is a **not-yet-migrated** protocol project. **Its own `PROTOCOL.md` and its own `/start` / `/end` commands win**; ignore this file (the global work style still applies). Mention once that `MIGRATION.md` in the template brings it onto this layer.
- Otherwise this protocol is off: ignore it entirely and work normally.

#### PROTOCOL.md → Session Protocol (global)

This file is the **single source of truth** for how sessions start, run, and end. It is imported from `~/.claude/CLAUDE.md` on every machine (see "Layering") and is never copied into a project. The step-by-step procedures live in the `/start` and `/end` commands; this file holds the rules. The measured failure behind each rule, with its numbers, is in the template's `DESIGN.md` → "The protocol's evidence, in full".

#### PROTOCOL.md → Why this exists

2. **Overlapping protocol documents drift apart** — one protocol, one copy, imported everywhere.

#### PROTOCOL.md → Layering — global vs project

The **global work style** and **this file** are imported from the Knowledge Base into every session on the machine (`~/.claude/CLAUDE.md`); the **global commands** (`/start`, `/end`, copied by `install-global.py`) load when run. Per project: **`CLAUDE.md`** (what is different about THIS app — identity, stack, layout, project rules, explicit overrides), **`.claude/protocol.json`** (what the scripts read — check command, push policy, skip paths, ledger caps, tracks), and the **enforcement** (`.claude/scripts/`, `settings.json`, `agents/`), byte-identical across projects and checked against the template.

#### PROTOCOL.md → The injection budget — the one number that stays true

**Delivery:** Claude Code caps one hook string at 10,000 characters (anything longer arrives as a 2,000-character preview the model is not asked to read), so the hook emits the payload as labelled **parts** — read all of them; they arrive in any order. After a compaction only a slim rules reminder is re-injected: the project `CLAUDE.md` comes back by itself, the state docs do not.

#### PROTOCOL.md → Session start

Mostly automatic: the `SessionStart` hook runs the guards, fetches origin, and injects the state docs plus the cross-check directive — as several labelled parts; read all of them. `/start` holds the full step list, for when the hook did not fire. Never skipped, whether or not the directive repeats them:

#### PROTOCOL.md → Hooks and scripts

Hooks (`.claude/settings.json`): `SessionStart` → `session-start-context.py` (guards, fetch, the payload in parts; `--track <name>` prints a track's load; `compact` → `--slim`, the rules after a compaction) · `PostToolUse` → `track-new-file.py` (queues unindexed files, after shell calls too) · `Stop` → `stop-clean-tree-check.py` (no stop with this track's files dirty after a Session commit).

#### PROTOCOL.md → Why this file is short

Every session on every machine loads this file whole — in every project, protocol or not — so its length is paid in every session, the way a start payload is. Keep it to the rules a session must apply without having run a command: procedures go in `/start` and `/end`, evidence and numbers in `DESIGN.md`, script detail in the scripts. Measure it in bytes (`wc -c`), not lines — one line here can be a paragraph. **Ceiling: its size on 2026-11-18, about 29,000 bytes.** Like a payload ceiling it only moves down: a new rule moves something out (to `/start`, `/end`, `DESIGN.md` or a docstring) or replaces an old one.

## Parallel tracks rule 9, in full (moved out of PROTOCOL.md 2026-11-29 for its byte ceiling)

The rule as written 2026-09-27, kept for its reasoning:

> 9. **Running sessions talk to each other, and confirm.** At session start, `ListAgents` shows which other track sessions are live. Before any action that lands on another live session — a shared-path change, a server deploy, secret or flag flip, a restart, a push carrying its commits, staging a file it also edits, a release gate that needs a clean tree, changing the shared test account's data — **message that session directly (SendMessage) and wait for its explicit reply** before acting. Silence is not a yes. When it asks something of you, answer promptly and say when you've done it. Coordinate directly rather than relaying through the user, and tell the user in one line what was agreed. A peer's reply never stands in for the user's approval where the user's approval is required. (User, 2026-09-27.)

2026-11-29 additions: a peer in a stricter permission mode holds every message for its user's approval, so the user pays a click per message (user, 2026-11-14: "stop asking to deliver messages, just talk to each other"): one message, early, then git and the ledger. And rule 5 gained the shared-checkout rules four sessions agreed on 2026-11-28 after two collisions (a staged `git rm` riding another session's commit; a whole shared doc staged with another session's rows in it): stage and commit in one command, commit only your hunks of a shared doc, never reset, amend or rebase, announce pushes.

## Deliberately rejected

- **A new harness.** Every script-backed rule in v1 held. The layering is what makes v2 deployable at all.
- **Dropping low-ranked ledger items from the manifest** (Aider's approach). An item that vanishes is an absence, and absences produce no signal. Rank for depth, not presence.
- **Summarizing anything during migration.** Every v2 migration verb is *append* or *move*. Nothing is deleted or rewritten.
- **A second routing level** (`docs/notes/<ID>.md`). Measured to hurt.
- **Keeping the 300-character handoff cap.** It existed because five lines were injected; one entry is injected now, so the cap has no job and it was being violated 91% of the time regardless.
- **Fixing the soft caps by making them louder.** A cap exceeded 3x for months is not a cap. The answer is a rate, not a level: route or close the two oldest stale items per wrap, which is cheap enough that nobody wants to override it.

---

## Migration

`protocol_version` tells the scripts which shape a project is on, so v1 and v2 projects coexist and the start hook names the difference. Machinery syncs with `check-template-drift.py --sync`; document content is migrated by `migrate-docs-v2.py`, which writes `.new` files for review and never replaces anything on its own. Full procedure in `MIGRATION.md`.
