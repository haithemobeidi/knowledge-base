# Session Protocol — the entry (global)

Every session on this machine loads this file. The protocol's rules are not loaded with it: they are `PROTOCOL.md` beside this file (its full path is in the code block in `~/.claude/CLAUDE.md`), and only a project on the protocol receives them.

**A repo is on the protocol when it carries `.claude/protocol.json`.** If the repo you are in has no such file:

- It has its own `PROTOCOL.md` at the root → it is a **not-yet-migrated** protocol project. **Its own `PROTOCOL.md` and its own `/start` / `/end` commands win** (the global work style still applies). Mention once that `MIGRATION.md` in the template brings it onto this layer.
- Otherwise the protocol is off: work normally.

**On the protocol, the rules arrive from the project's start hook**, in parts headed "Session protocol rules — part N of M"; they carry the same weight as this file. **If they are not in your context, read `PROTOCOL.md` whole before anything else, then follow it** — the project's scripts predate the hook that delivers them (it needs a template sync), the hook did not fire, or a resumed session started before they were delivered. Say in the start report that the rules were read by hand, and why if you know. **A subagent** (you were given one task by another session) skips all of this: the session that spawned you holds the rules, and you do the task.

**"Integrate the protocol"** (also: "set up / sync / update the protocol", "bring this project onto the template") is the one request that applies in ANY repo, including one where this protocol is off. Do it start to finish; the user should not have to name a single command:

1. **This machine first.** `git pull --ff-only` in the Knowledge Base clone (path at the top of `~/.claude/CLAUDE.md`), then `python "<KB>/claude-project-template/install-global.py"`. If it copied anything, say that open sessions pick it up after a restart, and carry on.
2. **Then this project, by what it is:**
   - has `.claude/protocol.json` → it is on the template: follow `<KB>/claude-project-template/README.md` → "Rolling out a template change" (check drift, `--sync`, `--adopt` if needed, the "Left for you" lines, the budget check, commit).
   - has its own root `PROTOCOL.md` or older start/end commands → `<KB>/claude-project-template/MIGRATION.md` from §0.
   - has neither → `README.md` → "Bootstrap a new project (agent procedure)".
3. **Ask only what is the user's to decide** — which paths each track owns, the check command, the push policy, anything a doc marks as a ruling — as one batch of questions, with a recommended answer for each. Everything mechanical, just do.
4. **Never while another session is open in the same checkout, and never mid-work or mid-wrap.** If either is true, say so and stop.
5. **Finish with a short report:** what changed, the payload size against its budget, anything left for the user, and what to look for in the next fresh session (the newest `MIGRATION.md` section says).

Every session on the machine pays for this file, so it holds only what a session needs before it knows whether the protocol applies; everything else belongs in `PROTOCOL.md`. Measure it in bytes (`wc -c`). **Ceiling: its size on 2026-11-18, about 3,300 bytes**; it only moves down.
