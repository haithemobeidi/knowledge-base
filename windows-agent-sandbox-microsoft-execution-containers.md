---
stack: [windows, security, sandbox, agents, node, rust]
kind: technique
last_verified: 2026-12-22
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

## On a drive other than C:, Node's native real path fails (microsoft/mxc#2025)

Inside the container, `GetFinalPathNameByHandleW` fails on every drive but C:, even for folders you granted: the container cannot ask Windows which letter a volume has (`QueryDosDeviceW`, microsoft/mxc #2025, open; the C: half, #1464, was fixed by a Windows update in late 2026). Node's `fs.realpathSync.native`, `fs.realpath.native` and `fs.promises.realpath` throw `EPERM`, so an agent whose working folder is on D: dies at start (Qwen Code: `EPERM: operation not permitted, realpath 'D:\...'` in `canonicalizeWorkspacePath`). `lstat`, reads and writes on the same folder work, and so does Node's own JavaScript `fs.realpathSync`. A list-only grant on the drive root (`processContainer.filesystem.enumeratePaths`) does not help.

The fix for Node is a preload that falls back to the JavaScript walk when that one call is refused. It changes how a path is spelled, never what the container allows:

```js
// --require this in every Node program inside the container
const fs = require('node:fs');
const { syncBuiltinESMExports } = require('node:module');
const refused = (e) => e && (e.code === 'EPERM' || e.code === 'EACCES');
const nSync = fs.realpathSync.native, nAsync = fs.realpath.native, nPromise = fs.promises.realpath;
fs.realpathSync.native = (p, o) => { try { return nSync(p, o); } catch (e) { if (refused(e)) return fs.realpathSync(p, o); throw e; } };
fs.realpath.native = (p, o, cb) => { if (typeof o === 'function') { cb = o; o = undefined; } nAsync(p, o, (e, r) => (refused(e) ? fs.realpath(p, o, cb) : cb(e, r))); };
fs.promises.realpath = async (p, o) => { try { return await nPromise(p, o); } catch (e) { if (refused(e)) return fs.realpathSync(p, o); throw e; } };
syncBuiltinESMExports(); // so `import { realpath } from 'node:fs/promises'` sees it too
```

Pass it as `NODE_OPTIONS=--require "C:/path/to/fallback.cjs"` with **forward slashes**: Node reads a backslash there as an escape and looks for `C:UsershaithAppData...`. Two limits: programs that are not Node (Chrome, a Rust build, which canonicalizes paths) still hit the bug on D:, so keep the container's temp and output folders on C:; and MCP servers the agent starts get the MCP SDK's reduced environment (`APPDATA`, `PATH`, `TEMP` and a few more, no `NODE_OPTIONS`), so the preload never reaches them.

## Chrome inside the container

A headless Chrome started by Playwright (`channel: 'chrome'`) works inside, but `@playwright/mcp` turns Chrome's own sandbox on, and Chrome cannot build its sandbox inside another one: it dies at start with `crashpad ... TransactNamedPipe: The pipe has been ended` and `crash server failed to launch, self-terminating`. Pass `--no-sandbox` to the MCP server; the container does that job. Give it an `--output-dir` on C: (the D: bug above, which its helper process hits without the preload). Its profile goes to the container's own `AC\Temp`, whatever `TEMP` says.

The other way round works too: a server inside the container is reachable from the PC on `127.0.0.1` (with `hostLoopback: 'allow'`), so a browser extension outside can connect in to a bridge the agent starts inside.

## Keep parts of an open folder read only

A `readonlyPaths` entry nested inside a `readwritePaths` entry holds: changing, creating, deleting and renaming in it are all refused, reading works. So the container can open a whole projects folder and still protect what the user runs outside it: the sandbox's own code (the app, its browser extension), and every project's `.git\hooks` and `.git\config`, which git runs silently the next time the user commits outside. Make the agent's permission-rules file read only too.

**Read-only hooks are not enough for git (2026-12-22, both proven in a real container).** The agent can write a `.git/commondir` file, which makes git take its hooks and settings from another folder, or rename `.git` away and put its own in place. Either runs a planted hook at the user's next commit. Refuse the creation of `commondir`, and hold each open project's `.git` in place while the container is up. A worktree needs its main repository open too: grant it only when that repository names the worktree back.

**Watching instead of locking.** Files that run by themselves (`.claude`, `.githooks`, what git runs) can stay writable if the app remembers them before each reply and compares afterwards, and again while a leftover program still runs. Compare with the state before the reply: a box that shows only the approved edit's own lines hides a line a script planted earlier. Undo has to close every container that can write there first. A lock is simpler and stronger; watching is for when the agent must be able to edit those files.

`available_tools_policy()` (the SDK's tool-folder finder) is a starting point, not a policy: on one PC it returned the user's PowerShell history folder **read-write** and reached into OneDrive and Tailscale. Keep only its read-only list, drop any drive root or the home folder, and add what it misses.

**Test a sandbox with content the model cannot know.** Asked to read `https://example.com`'s title while its browser was crashing, the agent answered "Example Domain" from memory and the check passed. Serve a page on loopback whose title is a random word, and assert on that word.

## One container per chat, and one home per container (2026-12-20)

When the app runs one container per chat (so a new folder for one chat restarts only that chat's agent), the agent's **state folder** must be per container too. Qwen Code's `QWEN_HOME` holds every chat's transcripts (`projects/<folder>/chats/<session>.jsonl`), session files, file history and a transcript index; opened read-write in every container, it let one chat's agent read another chat's history: the app's own permission rules asked first, but the wall did not stop a script. The fix that held (checked with a model asked to `cat` the other chat's transcript and list the shared home: both `Permission denied`):

- each container gets its own home beside the shared one (`homes/<chat-id>`, the id checked to be letters, digits and dashes), with settings and instructions **copied in at every start** (so one edit reaches every chat) and whole settings folders replaced, not merged;
- a chat's history **moves** (copy, then delete the original) into its home the first time it reopens there, before the protocol's `session/load`: a copy left behind would reopen stale if the container were switched off;
- the shared home, the app's own data and any folder **holding** them are never opened, whatever the user picks as the chat's folder or a key;
- the container's temp and browser-output folders are per chat as well;
- what the agent's "remember this" tool writes into its home's instructions file is merged back into the shared one at the next start, so memories stay global as before.

Folders opened mid-chat ("keys") are fixed at start, like everything else: a key restarts the chat's container, `session/load` reopens the chat (5 s here, its earlier words remembered), and a closed key closes the container now when idle, else when its reply ends. A key to a folder opened for changes keeps that folder's own `.git\hooks` and `.git\config` (and its sub-projects') read only, for the reason above.

## For the app

Run the whole agent inside one container rather than each command (the agent's own file tool writes from its main process). Its stdin works: with the Rust crate, `v1::spawn` plus `take_stdin()` on a ProcessContainer gives a live pipe (the README says only WSLC has one, but the process-container backend creates it in pipe mode), so a host can speak a line protocol such as ACP to the agent inside, start-up about 1.5 s. Access is fixed per run, so new folders mid-chat mean restarting the container and resuming the chat. OpenAI's Codex calls the same SDK ("mxc" mode); its other Windows mode, separate hidden local accounts created with one admin prompt, is the fallback when MXC is unavailable.
