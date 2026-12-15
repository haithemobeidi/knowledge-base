# Knowledge Base — Decisions

Append-only log of why this knowledge base is shaped the way it is. Newest entries at the bottom. Never rewrite past entries — supersede with a new one if a decision changes.

---

## 2026-04-20 — Extract `claude-project-template` from the source project

**Decision:** Snapshot the source project's `.claude/`, root `CLAUDE.md` / `PROTOCOL.md`, and `docs/` skeleton into `claude-project-template/` here.

**Why:** The source project (a Tauri 2 + Cloudflare Worker desktop app) had stabilized the session protocol (CURRENT_STATE overwrite, HANDOFF_LOG append, hook-enforced index, worktree guard, /start + /end). Re-deriving these for every new project was wasted ceremony. Canonical source of truth: this template; resync upstream when conventions meaningfully evolve.

**How to apply:** New projects start by copying this template wholesale, then customizing `<ProjectName>` / `<TODO>` markers. The template is *not* a generator — it's a paste-and-edit skeleton.

---

## 2026-04-13 — Canonize Tauri OAuth lesson

**Decision:** Promote the localhost-callback + bearer-token Tauri OAuth pattern into a standalone `tauri-desktop-oauth.md` lesson.

**Why:** Cookie-based desktop OAuth (custom URL schemes, `@daveyplate/better-auth-tauri`) was unreliable on Windows specifically. Wasted ~2 days debugging. The pattern that worked is identical to what VS Code / GitHub CLI / JetBrains do, so it generalizes beyond Tauri.

**How to apply:** Read before any new desktop project that needs Google/GitHub/etc. OAuth. Don't rebuild from scratch.

---

## 2026-04-13 — Canonize Tauri IPC serde lesson

**Decision:** Save the `#[serde(rename_all = "camelCase")]` rule as a standalone lesson.

**Why:** Lost an hour debugging `undefined` JS-side fields because Rust serializes `snake_case` and Tauri IPC pipes JSON through verbatim. Single-line fix; high embarrassment-cost if you re-discover it.

**How to apply:** Every Rust struct that crosses the `#[tauri::command]` boundary gets the attribute, no exceptions.

---

## 2026-04-13 — Canonize Cloudflare Worker + D1 setup

**Decision:** Save the zero-to-deployed command sequence as a standalone lesson.

**Why:** Setup spans 5+ tools (wrangler login, d1 create, schema, migrations, secrets, CORS) and the Cloudflare docs route through 4 different pages. Having the whole sequence in one file shaves 30+ minutes off any new Worker project.

**How to apply:** Read before bootstrapping any new Cloudflare Worker that talks to a native client.

---

## 2026-05-03 — Initialize as a git repo

**Decision:** `git init` the Knowledge Base. Add a top-level `.gitignore` covering `*.7z`, OS cruft, and per-machine Claude state.

**Why:** A knowledge base whose purpose is "lessons that should outlive any single project" needs version history. Without it, an accidental overwrite is unrecoverable. The `.7z` archive of the template was tracked-but-unexplained; gitignore it so future zips don't pollute the diff.

**How to apply:** Commit lesson edits as you make them. No formal session protocol here — this is a reference repo, not a project.

---

## 2026-05-03 — Surface the template in the root README

**Decision:** Restructure root `README.md` into "Project template" + "Lessons" sections. Mention `.gitignore.template` explicitly.

**Why:** The template was the biggest asset in the repo and invisible from the front door — README only listed the three lesson `.md` files. New users (and future-me) shouldn't have to `ls` to find it.

**How to apply:** When adding a new lesson or template artifact, update the root README's relevant section. If a third category emerges (e.g. shell snippets, prompt fragments), give it its own section rather than overloading "Lessons."

---

## 2026-05-03 — De-hardcode personal paths

**Decision:** Replace absolute Windows paths in `claude-project-template/README.md` and `tauri-desktop-oauth.md` with `$KB_TEMPLATE_DIR`-style env-var instructions and stack-relative descriptions.

**Why:** Hardcoded paths break silently when the KB moves or when someone other than the original author reads the lesson. The robocopy command in particular would `success` while copying nothing useful.

**How to apply:** Any future doc that needs to reference a path outside this repo gets an env var or a "the path is environment-specific" note. Never paste an absolute Windows path that someone else will execute.

---

## 2026-05-03 — YAML frontmatter on lessons + freshness rule

**Decision:** Each lesson `.md` carries `stack`, `kind` (howto/gotcha/recipe — borrowed from Diátaxis), and `last_verified` in frontmatter. Root README documents the rule.

**Why:** KBs rot when last-verified dates aren't tracked. Frontmatter is the cheap version of an index — readable by humans, future-MCPs, and `Grep`. Diátaxis split into subfolders is overkill for 3 files; revisit at ~10.

**How to apply:** New lesson? Add the frontmatter. Reread an old lesson and it's still right? Bump `last_verified`. Edit the recipe? Bump it in the same commit.

---

## 2026-05-03 — Ship `.mcp.json.template` with Cloudflare bundle

**Decision:** Add `.mcp.json.template` (opt-in, disabled-by-default) to the project template. Wires up Cloudflare's Workers Bindings, observability, and Browser Rendering MCP servers. Two additional servers (filesystem, sequentialthinking) included as commented-out examples.

**Why:** The Cloudflare MCP bundle is the single highest-ROI MCP for this stack — Claude can introspect live D1/R2/KV state and tail Worker logs without paste-paste-paste. Shipping disabled-by-default avoids surprising users with browser OAuth prompts on first launch.

**How to apply:** Each new project decides whether to enable. Rename to `.mcp.json`, comment out servers you don't want, restart Claude Code. First call to a CF server triggers OAuth.

---

## 2026-05-03 — Add Prerequisites + Troubleshooting to template README

**Decision:** Document `CLAUDE_PROJECT_DIR` as a harness contract that all four hook scripts depend on. Add a "hook didn't fire?" diagnostic ladder.

**Why:** Audit found that all four scripts silently no-op when `CLAUDE_PROJECT_DIR` is unset. Harness sets it, but if a wrapper / IDE plugin strips it, hooks vanish without output. Users won't know index tracking failed until they accumulate untracked files. Documenting the contract + giving a 5-step diagnostic is cheaper than refactoring the scripts to log loudly (which would compete with Claude Code's stdout).

**How to apply:** Future hook scripts that depend on env vars get the same treatment — document the dependency, add a one-liner diagnostic.

---

## 2026-05-03 — Add agent-readable bootstrap procedure to root README

**Decision:** Add an "Agent instructions — copying this into a new project" section at the top of the KB root README. Lists trigger phrases, a 7-step bootstrap procedure, and explicit "do not copy lessons / do not auto-load lessons" rules.

**Why:** The right workflow is "open Claude Code in a new project, point it at the KB, say 'copy the KB over.'" That requires Claude to read a procedure on arrival. Without one, each project's bootstrap drifts based on the prompt the user remembers to type. Putting it in the README means every time Claude lands in the KB it sees exactly what to do — no guessing, no token-waste on lessons that don't apply.

**How to apply:** When bootstrapping a new project, the user only needs to say "copy the KB over" (or any of the listed trigger phrases). Claude reads the README, runs the procedure, asks one stack question, customizes accordingly. Lessons stay parked unless explicitly pulled in.

---

## 2026-07-04 — Canonize the stale-dist / stacked-bug post-mortem

**Decision:** Promote the Playmoir BUG-48 post-mortem into a standalone `monorepo-stale-dist-zod-strip.md` lesson (kind: postmortem-playbook).

**Why:** A cross-device sync bug burned two full sessions because it was two independent bugs stacked in one pipeline, each masking the other. The client half is a trap that will recur in any pnpm/turbo monorepo whose workspace packages export `dist/`: git-clean at the right commit while the runtime imports a week-old artifact, with Zod's default key-stripping turning the mismatch into silent data loss instead of an error. The debugging methods that cracked it (stage-by-stage verification, protocol-level stream capture with a self-minted client token, healthy-machine control comparison, committed self-classifying runbook for a remote agent on the second device) are all reusable beyond this stack.

**How to apply:** Read when a feature works on one machine but not another despite identical git state, when a field exists in the DB but arrives `undefined` in the UI, or before debugging any multi-stage sync pipeline. The structural fix menu (turbo `dependsOn: ["^build"]`, source-condition exports, drift-guard) belongs in every new monorepo's setup.

---

## 2026-07-08 — Full-project mining pass: 9 new lessons in one sweep

**Decision:** Canonize nine new lessons from a deliberate "read the whole project and pull out what generalizes" pass on Playmoir, rather than waiting for each pattern to justify itself one incident at a time: `n-copies-of-truth-drift-guard.md`, `shared-schema-multiple-projections-drift.md`, `motion-design-token-system.md`, `material-tier-glassmorphism-tokens.md`, `clip-path-shared-element-morph.md`, `runtime-animation-profiler-hud.md`, `steam-library-integration.md`, `derive-dont-track-ui-flags.md`, `tombstone-vs-hide-for-mirrored-data.md`.

**Why:** Most of Playmoir's hard-won lessons up to this point were captured reactively — right after an incident, as a postmortem. That's the right trigger for *bugs*, but it systematically misses **architecture that was designed well the first time** (the motion token system, the material tiers, the clip-path morph technique) because nothing broke, so nothing prompted a lesson. Those patterns were sitting in code comments, un-mined, until asked for directly. Two of the nine (the drift-guard and the shared-schema-projection lesson) *are* incident-driven — the user was mid-way through describing a real drift-guard they were about to build in another session when this pass ran, confirming the pattern's value in real time. The Steam integration and tombstone-vs-hide lessons came from deep research docs (`N1_DELETE_TOMBSTONE_RESEARCH.md`) that already existed in the source repo but had never been distilled down to KB form.

**How to apply:** Don't wait solely for postmortems to trigger a KB entry. When a project has been running long enough to accumulate deliberate, non-obvious design decisions (a token system, a research doc, a hand-rolled parser with real gotchas), a periodic "mine what generalizes" pass — reading the whole project fresh, cross-checked against what's already in the KB to avoid duplication — surfaces things a reactive-only policy misses. Use sub-agents to parallelize the reading (design system vs. integration code vs. docs sweep) since a full-project read is too much for one context window, then synthesize and write the lessons directly rather than relaying the sub-agents' raw reports.

---

## 2026-07-20 — Second mining pass: 3 new lessons + 4 surgical updates from one week of Playmoir work

**Decision:** Canonize three new lessons from Playmoir's 2026-07-16 → 07-18 work — `dry-modularity-audit-playbook.md`, `byo-api-key-client-direct-tier.md`, `local-sqlite-app-wide-change-signal.md` — and update four existing lessons with concrete production incidents that either confirmed a rule or extended one to a new context: `tombstone-vs-hide-for-mirrored-data.md` (BUG-52, the write-through-must-never-re-insert rule caught live), `steam-library-integration.md` (BUG-53, the authoritative-scan-diff pattern generalized from local scans to remote REST pulls, plus a new "competing local authority" exclusion gotcha), `n-copies-of-truth-drift-guard.md` (the `prepare`-lifecycle-script trick for auto-activating a committed git hook nobody remembers to enable locally), `monorepo-stale-dist-zod-strip.md` (its own "structural fixes" menu, resolved for real ~2 weeks after being written — closing the loop on a lesson that predicted its own fix).

**Why:** A full week of dense feature work (Steam Tier 3 BYO key, AI BYO key, a 4-agent DRY audit and its Tier-1 execution, a systemic reactivity fix, two production sync bugs) had gone by with no KB update — the user noticed and asked for a dedicated pass rather than waiting for the next incident to trigger one, echoing the 2026-07-08 mining-pass rationale. Two things distinguished this pass from a pure "new lesson" hunt: (1) several commits were the delayed *resolution* of an already-canonized lesson's open "structural fixes" menu, which is worth recording as a closed loop, not just a new fact; (2) two bugfixes (BUG-52, BUG-53) were textbook confirmations of rules already written down, better captured as a concrete incident citation inside the existing lesson than as a duplicate new one.

**How to apply:** When updating the KB after a dense work period, don't only ask "what's new" — also grep recently-closed items against existing lessons' open questions/menus ("structural fixes," "when picked up," deferred items) to see if any were quietly resolved, and check recent bugfixes against existing rules before writing a new lesson for what might just be that rule's first real confirmation.

---

## 2026-07-27 — Add a static, faceted-filter browser UI (`kb-browser.html`)

**Decision:** Add `build-kb-browser.py` (stdlib-only Python; parses each lesson's `stack`/`kind`/`last_verified` frontmatter plus its one-liner from this README's Lessons list into a JSON dataset) and `kb-browser.template.html` (the UI shell), which together generate a single self-contained `kb-browser.html` — sidebar facets for `kind` and for `stack` tags grouped into language/framework/platform/cloud/auth/etc. categories, full-text search, a staleness indicator tied to the existing freshness rule, and a modal detail view with a small built-in markdown renderer (headers, fenced code, tables, lists, blockquotes). No server, no external dependencies, no build tooling beyond the one script.

**Why:** The KB crossed 40 lessons and grep/README-skimming stopped scaling as a way to look through it. The `stack`/`kind` frontmatter (added 2026-05-03 specifically as "the cheap version of an index") already carried everything needed for faceted filtering — it just had no surface. A generated static file, not a live app, matches this repo's own dependency-light bias (see `references.md`'s "What's deliberately NOT here") and keeps the `.md` files the single source of truth; the browser is a read-only projection, never edited directly.

**How to apply:** Run `python build-kb-browser.py` after adding or editing a lesson to keep `kb-browser.html` in sync — same discipline as the `last_verified` bump, not hook-enforced (this repo still deliberately has no session protocol). Edit `kb-browser.template.html` to change the UI; never hand-edit the generated `kb-browser.html`, it's overwritten every run. A `stack` tag not yet in the generator's `TAG_GROUPS` map falls into an "Other" facet group automatically rather than breaking generation — add a real mapping once a new tag recurs.

---

## 2026-07-27 — Canonize "patch the consumer, not the value" from a binary-patching session

**Decision:** Promote the reusable half of a game-executable ultrawide patch into a standalone `patch-the-consumer-not-the-value.md` (kind: playbook, stack: `[any]`). Checked first against `instrument-before-patching.md` per the 2026-07-20 "is this just an existing rule's first confirmation?" discipline — it isn't. That lesson is about *invisible failures and logging decisions before the next patch*; this one is about *choosing what to target* in an artifact you can't rebuild. Adjacent, non-overlapping, both kept.

**Why:** The domain (game modding) is a one-off for this KB, but the generalizable core is not: every published recipe for this class of problem is value-shaped ("find the constant, overwrite it"), and that advice is *wrong by default* in any engine/asset or app/remote-config architecture, because the binary consumes the value rather than originating it. The failure is silent — the patch applies perfectly to an irrelevant byte — which is exactly the kind of expensive, non-obvious lesson this KB exists to capture. The supporting practices (mine accidentally-shipped debug symbols, cross-validate an address two independent ways before writing, prefer length-preserving edits, distribute by uniqueness-measured signature rather than offset) transfer to vendored `.dll`s, minified bundles, and firmware without modification.

**How to apply:** Reach for it whenever the task is "change one behavior in something I can only edit as bytes." Two rules do most of the work: (1) locate the *branch that reads* the value, not the value; (2) if you're handing the fix to anyone else, scan for a signature whose uniqueness you have actually measured and refuse to write on anything but exactly one match — a hardcoded offset corrupts installs on the next update. Also note the diagnosis lesson embedded in it: one visible symptom often spans several mechanically distinct causes at different layers, and asking "what does it actually look like?" is cheaper than a launch-and-inspect cycle against the wrong hypothesis.

---

## 2026-08-11 — Canonize the MV3 service-worker fetch bridge + extract it as a reusable module

**Decision:** Promote the Muck Rack Support Assistant's CORS-bypass service worker into `mv3-service-worker-fetch-bridge.md` (kind: pattern, stack: `[chrome-extension, manifest-v3, typescript]`), and simultaneously extract a cleaned-up implementation into a standalone `mv3-fetch-bridge` TypeScript module (sibling Vibe Projects folder; typed protocol, allowlist + SSRF-safe probe validation, per-host rate limiting, vitest suite). Checked against neighbors first per the 2026-07-27 discipline: the KB had zero Chrome-extension content, so the core is new ground; `db-backed-auth-503-not-401.md` (error taxonomy: "can't know ≠ not authorized") and `byo-api-key-client-direct-tier.md` (privileged-context + one-branch-point argument) overlap on sub-components and are cross-linked rather than re-derived.

**Why:** The bridge accumulated four production-verified traps that review alone would not catch — a dead `status === 302` auth branch (fetch follows redirects; the caller had already grown a final-URL workaround comment), a per-exact-URL rate limiter that a batch feature sailed straight through, an ArrayBuffer branch that JSON-serialized to `{}` in transit, and a forged browser-header block that was mostly silently dropped. It also deliberately inverts three existing lessons' "never rely on cookies from native apps" rule (extension SW shares the browser's jar — both are the same rule: fetch from the context that holds the credential), which needed naming so the KB doesn't appear to contradict itself. The module exists because a second consumer is already planned (an Intercom/Slack/Linear ticket-matching extension), which crosses the "reusable, not just recordable" threshold.

**How to apply:** Read the lesson before building any extension feature that scrapes an authenticated site. Start new extensions from the `mv3-fetch-bridge` module instead of copying the Muck Rack service worker; the module's README carries the wiring and manifest requirements.

---

## 2026-09-06 — Canonize the "app export as read channel" pattern; extend the Steam lesson with save-location time skew

**Decision:** Add `app-export-as-read-channel-into-private-storage.md` (kind: pattern, stack: `[android, adb, debugging, any]`). Extend `steam-library-integration.md`'s adjacent-domain section (save-file locations) with the rule that save-location rules and save data have independent timelines, plus the first-upload Steam Cloud conflict and its "keep local" resolution, rather than opening a second Steam article. Neighbours checked first: `patch-the-consumer-not-the-value.md` ("mine what shipped by accident" — same instinct, but for binaries you can read, not storage you can't), `dev-path-fallback-hides-missing-bundled-asset.md` (an absolute path leaking into an artifact treated as a bug, never as a tool), `negative-control-before-trusting-a-probe.md` (empty result ≠ absence, but no rules-vs-data time-skew variant), and the Steam lesson's own ludusavi paragraph (recommends the rule source with no warning that it describes the current build). None says either thing.

**Why:** Source of both: a real case on an AYN Odin 3 running GameNative (Steam-on-Wine for Android), unrooted, app not debuggable. A game's cloud saves "weren't exporting or syncing" (0-byte export, "no save found") while the save was visibly loading in-game. The game's post-launch hotfix had added Steam Cloud rules pointing at a per-SteamID folder the launch build never wrote to; the launcher only looked where the rules pointed. The only read channel into the launcher's private storage turned out to be its own export feature — whose manifest handed over the container path scheme and the SteamID64 that two hours of source reading had only guessed at — plus the container's D:→Download drive mapping. Both mechanisms are transferable well beyond Steam and Android.

**How to apply:** When an app says "no data" and you can't read its storage: (1) prove the direct routes are closed in thirty seconds, (2) trigger the export and read its manifest before its payload, (3) if the export is empty, read where the export code *searches* and diff that against where the data *is* via a drive mapping or in-sandbox file manager. When a game gains cloud saves in a patch: update first, let it migrate, then resolve the first-upload conflict from the machine holding the progress.

---

## 2026-09-08 — Restructure the project template into global + project layers; codify parallel tracks and ledger caps

**Decision:** Split `claude-project-template/` into `global/` (work style, session protocol, `/start` + `/end` commands — imported into every session on a machine by `install-global.py`, which writes `@import` lines into `~/.claude/CLAUDE.md` and copies the commands) and `project/` (the copy-in skeleton: an outlined `CLAUDE.md` holding only what is different about one app, a `.claude/protocol.json` carrying every per-project setting the scripts need, and byte-identical scripts checked by a new `check-template-drift.py`). Add a "parallel tracks" section to the protocol (track declared at start, per-track ID prefixes with independent counters, owned vs shared paths, a stop hook that tolerates the other track's dirty files only inside its owned paths, per-track NEXT ACTION sections and handoff fields, push-publishes-the-whole-branch reporting). Add hard ledger caps (600 chars per item, truncated at injection; soft max 30 open; 45-day stale flag) and the four-part worthiness test. Fold in the source projects' later evolutions: the `/end` build/drift guard as `check_command`, spine-cell brevity, the content-based secret scanner.

**Why:** Three measured problems. (1) The template had fallen behind its live copies — Playmoir and TrainerKit each grew rules (build guard, spine brevity, secret scan) that never came back, and six projects held six drifting versions of the same work-style text. (2) Two concurrent sessions (desktop + Android, same checkout, same branch) ran on folklore: seven ID-collision repair commits in a month, the other session's files at risk of being staged, a CURRENT_STATE with hand-split paragraphs; the KB already held the fix (`parallel-writers-minting-ids-collide.md`) but the protocol had never absorbed it. (3) The ledger became what it was built to prevent: 99 open items averaging 2,500 characters, ~250KB injected at every session start; the cap rule approved on 2026-07-29 (Playmoir L-114) was never written down. Claude Code's own layering (user-level `CLAUDE.md` + project `CLAUDE.md`, `@import` with absolute paths, user-level commands with project-level precedence) makes the global/project split free to build; verified against the docs the same day. The user's own framing — a base process that is never edited plus a per-project file that augments it through a fixed outline — is what the project file's three tests (contradiction → Overrides only; actionable; app-specific) implement; the "capability compatibility" half of the idea was replaced by those tests because rules are instructions, not functions with limits.

**How to apply:** New projects: `install-global.py` once per machine, then copy `project/` and fill `CLAUDE.md` + `protocol.json` (procedure in the template README). Existing projects: `MIGRATION.md`, one session, never concurrent with another session in the same checkout — Playmoir's migration is scheduled as its own session. After every KB pull, rerun the installer so the command copies refresh. Enforcement stays in each repo on purpose (a fresh clone is protected on day one); prose lives here once.

---

## 2026-09-09 — Redesign the site, add the Process collection, publish a hosted copy

**Decision:** Rebuild `kb-browser.template.html` as a three-pane reading site (filters rail, lesson ledger, 76-character reading column with a table of contents) with the freshness rule as its visual signature — every row and every article carries its verified date with a fresh/aging/stale mark, and a stale article says so before you read it. Add a **Process** collection that renders the template's docs (global rules, commands, project skeleton, migration, this repo's decisions and references) next to the lessons, so the process is browsable in the same place as what it produced. The generator now emits two files from one template: `kb-browser.html` (a full document for offline use, committed) and `kb-browser.artifact.html` (a fragment, gitignored) that the Artifact tool publishes as a hosted page; cross-references between lessons resolve inside the site. Type: Bricolage Grotesque for titles, IBM Plex Sans and Mono for reading and code; a teal accent on a faintly green-grey paper, with a matching dark theme.

**Why:** The user asked for a site that looks like a decent knowledge base rather than a filter panel, and for a copy reachable from any device without the clone. The 2026-07-27 browser was a faceted card grid with a modal; at 83 lessons it read as a list of chips. Keeping one template for both outputs means the offline file and the hosted page cannot drift, and the JSON-embedded dataset is still stdlib-only to build.

**How to apply:** `python build-kb-browser.py` after any lesson or template-doc change; commit `kb-browser.html`; republish `kb-browser.artifact.html` with the Artifact tool using the URL recorded in the README so the hosted page updates in place. Edit the template, never the generated files. The `kb` agent and the hook scripts are unaffected: the site is a read-only projection of the `.md` files.

---

## 2026-12-15 — The Knowledge Base runs on vibe-harness itself

**Decision:** The KB moves onto vibe-harness as a single-track project: the engine installed at the root (`install.py --project .`), `AGENTS.md` (with `CLAUDE.md` importing it) for the instructions, the next step in `.vibe/batons/main.json`, each open loop a Vault item, the standing state in `docs/APP_STATE.md`, the two old state docs whole in `docs/archive-v2/`. Check command: the harness's own tests. Push policy: ask (a lesson another project's session writes here at its wrap still pushes without asking). Supersedes the "deliberately minimal" setup (two plain documents, no hooks, no ledger), which was recorded only in the old `CURRENT_STATE.md` preamble.

**Why:** The founder asked "when i make updates shouldn't they be saved/worked on in the same way?" The reasons for keeping the KB plain no longer held: 41 of the 87 commits from 2026-11-15 to 2026-12-15 were template, harness and board work over many sessions, not lessons; `CURRENT_STATE.md` had reached 27,224 characters, more than the 25,000 the protocol lets a project load at start, with superseded paragraphs kept inline; it had gone stale (its next action said the board commits were unpushed after they were on GitHub) and nothing checked it; nothing loaded it, so a session knew the state only if it thought to read it; and on the board the KB showed a next action only, with nothing the founder could steer. One assumed cost proved false: the board finds a harness project by its `.vibe/config.json`, so it reads the KB like any other without a change.

**How to apply:** A session opened in this folder gets the baton, the rules card and the Vault count line from the hook. Change the engine in `vibe-harness/project/.vibe/`, never in `.vibe/`, then rerun `python vibe-harness/install.py --project .`. File caps skip `claude-project-template/project/.claude/` (the copies every project carries), and that debt stays visible as a Vault item.
