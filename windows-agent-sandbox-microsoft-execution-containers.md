---
stack: [windows, security, sandbox, agents, node, rust]
kind: technique
last_verified: 2026-12-18
---

# Microsoft Execution Containers can sandbox a Node coding agent where a restricted token cannot

**One-liner:** Microsoft Execution Containers (MXC: the `@microsoft/mxc-sdk` npm package, the `mxc-sdk` crate, MIT, generally available on Windows 11 since 2026-10-07) runs a whole Node coding agent with no admin setup and no extra account, and Windows refuses everything outside the folders you list. A local agent built, ran and committed a Rust project inside one with approvals off, while its writes outside (file tool, shell, a Python script), a read and a delete were all refused. Unlike a [restricted token](./windows-write-restricted-token-still-lets-a-program-delete.md), piped child processes, git, cargo and Windows' own HTTPS work inside. It needs five settings it does not tell you about.

*LLM Hub, Windows 11 26H2 (build 26300.10251; process isolation needs 26100.9278 on 24H2, 26200.9278 on 25H2, 26300.9550 on 26H2), SDK 1.3.0, 2026-12-18. Each finding was checked against the same command outside the container, and the refusals on disk.*

## The settings that make it work

- **`ui: { disable: false }`.** With UI denied (the default), every program that loads `user32.dll` dies at start with `0xC0000142` (DLL init failed): Node, git, cargo, PowerShell. Only programs like `curl.exe` run. Clipboard and input injection stay separately denied.
- **`network: { egress: { default: 'allow' }, ingress: { hostLoopback: 'allow' } }`** to reach a model server on the same PC: without `hostLoopback` the agent's calls to `127.0.0.1` time out.
- **Every tool folder in `filesystem.readonlyPaths`**, including `C:\Program Files\nodejs`: inside, a folder not listed may be invisible (Node's own `process.execPath` "does not exist", so it cannot start a child Node). List the agent's own install, `.cargo`, `.rustup`, Python, Git, `.gitconfig`, and the Visual Studio Build Tools and Windows Kits folders. The policy is applied per run and cleared on exit, fast even for big folders, and left no permission or profile behind.
- **The MSVC environment passed in** (`INCLUDE`, `LIB`, `LIBPATH`, `PATH` and the `VC*`/`WindowsSdk*` variables from `vcvars64.bat`): cargo cannot query Visual Studio's setup COM from inside, and says "please ensure that Visual Studio 2017 or later ... were installed".
- **`QWEN_CODE_NO_RELAUNCH=1`** (or the agent's equivalent) and its memory flag on the command line, if the agent relaunches itself at start.

## What works and what does not

Works: Node starting children with piped output, busybox-w32 as a shell, git (commit, status), cargo build and run, Python, `nvidia-smi`, HTTPS from Node and from schannel (`curl.exe`). Files the agent writes belong to the user, so git sees no "dubious ownership". `LOCALAPPDATA` points at the container's own profile.

Does not: Git Bash (MSYS2 `fork()` fails, microsoft/mxc #1962, open; use busybox-w32, which also starts about 20% faster), pnpm (it cannot create its project link or `node_modules` links inside; run installs outside the container), WMI queries, Windows Script Host (`cscript` cannot load its settings).

Held, against a control that went through: running a script that writes outside, and asking `explorer.exe` to open it. Not yet tested: WMI process creation from a client that starts, Explorer over COM, scheduled tasks, BITS.

## For the app

Run the whole agent inside one container rather than each command (the agent's own file tool writes from its main process). Access is fixed per run, so new folders mid-chat mean restarting the container and resuming the chat. OpenAI's Codex calls the same SDK ("mxc" mode); its other Windows mode, separate hidden local accounts created with one admin prompt, is the fallback when MXC is unavailable.
