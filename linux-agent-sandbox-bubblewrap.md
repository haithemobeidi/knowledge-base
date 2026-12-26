---
stack: [linux, security, sandbox, agents, bubblewrap, rust, git]
kind: technique
last_verified: 2026-12-25
---

# Bubblewrap can wall in a coding agent on Linux; the holes are the session bus, `.git`, and a home that pretends to save

**One-liner:** `bwrap` gives a local coding agent a read-only system, an empty home and only the folders you list, with no admin rights. Four things it does not tell you: `--die-with-parent` follows the *thread* that started it, `/run/user` is a door out of the sandbox, a project's `.git` can be swapped unless each folder on the way is its own mount, and writes to a stand-in home seem to work and then vanish.

*LLM Hub (Tauri, Rust), CachyOS, 2026-12-25. Checked with a Node probe run inside real rooms that tries each reach and prints what got through, with allowed actions (read the project, commit, run cargo) in the same run as the control. The Windows counterpart is [windows-agent-sandbox-microsoft-execution-containers.md](./windows-agent-sandbox-microsoft-execution-containers.md).*

## The shape

- `--unshare-user --unshare-pid --unshare-ipc --unshare-uts --unshare-cgroup-try --disable-userns --new-session --die-with-parent --cap-drop ALL`
- The system folders (`/usr`, `/etc`, `/opt`, `/sys`) with `--ro-bind-try`; `/bin`, `/lib` and friends recreated as links where the distro has them as links.
- `--proc /proc --dev /dev`, a private folder bound on `/tmp`, `--tmpfs` on the home folder, then the opened folders bound on top, parents before children.
- The environment cleared, and a short list passed on by name. The app's own variables may hold keys.
- The network is left shared so the agent reaches a model server on `127.0.0.1`. It then reaches everything else on this computer's own addresses too: a choice to write down.

## The traps

- **`--die-with-parent` means the parent thread.** It is a parent-death signal, and Linux ties that to the thread that made the child. Started from a thread pool (tokio's blocking pool), a sandbox can end by itself when that thread is retired. Start every sandbox from one thread that lives as long as the app.
- **Never open `/run/user`.** It holds the desktop's session bus, and a program that can talk to it can ask the desktop or `systemd --user` to do things outside the sandbox. This got through in practice: the app offered to open the folder an agent had named, the user said yes, and the agent used it to look into desktop settings. A list of folders that may never be opened has to be checked when a permission is *used*, not only when it is offered, or old permissions keep working.
- **Read-only `.git/hooks` is not enough.** The agent can rename `.git`, or a folder above it, and put its own in place; the planted hook runs at the user's next commit, outside. A mount point cannot be renamed from inside, so bind `.git` and every folder between it and the opened one onto themselves, then bind the hooks and config read only. Skip this inside a place that is read only as a whole: re-binding its `.git` writable opened exactly that hole.
- **A tmpfs home lies.** A write to `~/Desktop/note.txt` succeeds, the agent reports success, and the file is gone when the sandbox ends. Put `--remount-ro <home>` after the other mounts, so it fails loudly.
- **Mask logins that sit among tools.** `~/.cargo` is needed, `~/.cargo/credentials.toml` is not: bind `/dev/null` over it.

## What it cannot do

Bubblewrap cannot forbid a file that does not exist yet, so `.git/commondir` (which points git at hooks elsewhere) can still be created. Watch for it and show it to the user after the run. Windows' containers can refuse it up front.

## Test it by reaching, not by reading the flags

Every hole above looked fine on the command line. Keep the probe as a test: beside the refusals (other projects, `~/.ssh`, browser profiles, the session bus, other processes, `unshare`, `mount`, hook writes, renames) assert the things that must still work, or a sandbox that refuses everything passes.

Related: [an-agents-approval-gate-fails-at-its-edges-not-its-rules.md](./an-agents-approval-gate-fails-at-its-edges-not-its-rules.md).
