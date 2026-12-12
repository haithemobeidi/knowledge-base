# Session Protocol — the entry (global)

Every session on this machine loads this file. The protocol's rules are `PROTOCOL.md` beside it (full path in `~/.claude/CLAUDE.md`'s code block); only a project on the protocol receives them.

**A repo is on the protocol when it carries `.claude/protocol.json`.** If the repo you are in has no such file:

- It has `.vibe/config.json` → it runs **vibe-harness**: its start hook delivers the Baton and `.vibe/RULES.md`, `PROTOCOL.md` does not apply, and `/start` / `/end` follow its own `.claude/commands/`.
- It has its own `PROTOCOL.md` at the root → a **not-yet-migrated** protocol project: **its own `PROTOCOL.md` and `/start` / `/end` win** (the global work style still applies). Mention once that `MIGRATION.md` in the template brings it onto this layer.
- Otherwise the protocol is off: work normally.

**On the protocol, the rules arrive from the project's start hook**, in parts headed "Session protocol rules — part N of M"; they carry the same weight as this file. **If they are not in your context, read `PROTOCOL.md` whole before anything else, then follow it** (scripts that predate the hook need a template sync; or the hook did not fire; or a resumed session began before delivery). Say in the start report that you read them by hand, and why if known. **A subagent** (given one task by another session) skips all of this: the session that spawned it holds the rules.

**"Integrate the protocol"** (also: "set up / sync / update the protocol", "bring this project onto the template") is the one request that applies in ANY repo, including one where this protocol is off. Do it start to finish, without the user naming a command:

1. **This machine first.** `git pull --ff-only` in the Knowledge Base clone (path at the top of `~/.claude/CLAUDE.md`), then `python "<KB>/claude-project-template/install-global.py"`. If it copied anything, say open sessions pick it up after a restart.
2. **Then this project, by what it is:**
   - has `.claude/protocol.json` → it is on the template: follow `<KB>/claude-project-template/README.md` → "Rolling out a template change" (check drift, `--sync`, `--adopt` if needed, the "Left for you" lines, the budget check, commit).
   - has its own root `PROTOCOL.md` or older start/end commands → `<KB>/claude-project-template/MIGRATION.md` from §0.
   - has neither → `README.md` → "Bootstrap a new project (agent procedure)".
3. **Ask only what is the user's to decide** — which paths each track owns, the check command, the push policy, anything a doc marks as a ruling — as one batch of questions, with a recommended answer for each. Everything mechanical, just do.
4. **Never while another session is open in the same checkout, and never mid-work or mid-wrap.** If either is true, say so and stop.
5. **Finish with a short report:** what changed, the payload size against its budget, anything left for the user, and what to look for in the next fresh session (the newest `MIGRATION.md` section says).

Every session on the machine pays for this file: it holds only what a session needs before it knows which protocol applies; the rest belongs in `PROTOCOL.md`. Measure it in bytes (`wc -c`). **Ceiling: its size on 2026-11-18, about 3,300 bytes**; it only moves down.
