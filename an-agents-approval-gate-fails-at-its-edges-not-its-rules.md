---
stack: [agents, security, llm, approvals]
kind: technique
last_verified: 2026-12-23
---

# An agent's approval gate fails at its edges: the folder it thinks it is in, the time between yes and run, and the yes given earlier

**One-liner:** the rules of a "may this step run?" gate are the easy part. The holes sit around them: the command's real folder, a batch approved before its first step ran, a remembered yes that leaned on a box you later removed, and rules that quietly counted on a sandbox. Go through the list below whenever you add a mode, an agent or a wider yes.

*LLM Hub, 2026-12-22 and 23: one gate for two agents (Claude Code, and a local agent in a Windows container), with a skip mode, trusted sites and Windows Hello. Most of these were found by independent reviews of finished, passing code; the fixes were then tried with real agents.*

## Skipping questions

- **A "skip permissions" mode is a list of what may pass, not a removed question.** The question was also catching things nobody had listed: a push from a folder open only for reading, `git@host:` addresses, `GIT_SSH_COMMAND=…`, `rm -rf .* *`, `-g` installs, `gh -R other/repo`.
- **Keep it in memory only.** A skip mode that survives a restart is one the user forgot about.
- **A remembered yes is only as safe as the boxes around it.** "Allow clicks for this chat" was fine while opening each page asked. A mode that opened any page without asking turned it into clicks everywhere. When a mode removes a box, look for every wider yes that relied on it, and stop offering and honouring it there.

## Between the yes and the run

- **Check a place again when the step runs.** Agents send steps in batches: all are approved before the first one runs, and the first can move the page (or folder) the others were approved for.
- **Tie a permission to its exact call and its reply, not to a clock.** A ticket for one tool with these arguments, used once, dead when the reply ends. A time limit breaks when the user takes ten minutes over a box.
- **A box can be open for an hour.** Recompute what it described (which files, how many) after the yes.

## Where the command really is

- **A shell can keep its folder between calls.** After one `cd src`, a gate that starts every command at the project root looks at the wrong files and says nothing. Pin the shell (see `claude-code-cli-as-a-subprocess-loads-the-users-whole-setup.md`) or track the folder.
- **Follow `cd` inside the command**, and treat `( … )`, `cd -`, `pushd` and `popd` as "not known".
- **Never fill in shell variables from your own process.** `for path in a b; do rm "$path"; done` became Windows' `PATH`. Only `~` and `$HOME`; the rest is unknown.
- **"Unknown" must ask.** "Nothing found" and "could not tell" are different answers; returning an empty list for both is the bug.

## A gate for named things (logins, the app's own data)

- Count the folder itself, not only what is in it, and every folder above it that a wider yes would open.
- Read every field a tool searches with, patterns included, not just its path.
- Match whole words. `platform` contains `rm` and `-Uri` contains `ri`: a gate that cries wolf gets clicked through. A commit message that mentions `.npmrc` is not a read of it.

## Reusing the rules for a second agent

Rules written for a sandboxed agent lean on the sandbox without saying so. Before giving them to an agent without one, check again: new files outside the project, links inside the folder that lead out, `cd`, network paths (canonicalizing can turn a share into something that looks relative) and uploads.

Related: `an-agents-deletes-can-be-undone-with-hard-links-set-aside-first.md`, `windows-agent-sandbox-microsoft-execution-containers.md`.
