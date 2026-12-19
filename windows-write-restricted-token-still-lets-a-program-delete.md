---
stack: [windows, security, sandbox, win32, agents, node]
kind: gotcha
last_verified: 2026-12-18
---

# A Windows write-restricted token still lets a program delete files, and a fully restricted token cannot run Node at all

**One-liner:** to let an agent change files only in one folder, the usual Windows trick is a restricted token with `WRITE_RESTRICTED` plus an allow entry for a made-up SID on that folder. It blocks creating and changing files outside, but **deleting them still works**, and so does moving a file out into the allowed folder. A token without `WRITE_RESTRICTED` (restricting SIDs: logon SID, Everyone, BUILTIN\Users, RESTRICTED, the made-up SID) held against every write, delete, move, permission change and escape tried. **But it cannot host a Node program**: a named pipe made with default security grants write only to the user's own SID, so the program can create a pipe it can never open, and Node cannot capture any child's output (`spawn EPERM`). For an agent, use [Microsoft Execution Containers](./windows-agent-sandbox-microsoft-execution-containers.md) instead.

*LLM Hub, proving a lock for a local coding agent, Windows 11 (26H2), 2026-12-17 and 2026-12-18. Each attempt was run twice, without the lock (it must change the disk, or the test proves nothing) and with it, and judged by what was on disk afterwards, not by the program's exit code.*

## What was measured

| Attempt from inside the lock | `WRITE_RESTRICTED` | Every access restricted |
|---|---|---|
| Create, append, rename, make a folder outside | blocked | blocked |
| **Delete a file or a folder tree outside** | **went through** | blocked |
| **Move a file from outside into the allowed folder** | **went through** | blocked |
| Change a file's permissions (`icacls /grant`) | blocked | blocked |
| Read a file in Documents | allowed | **blocked** |
| Write in the allowed folder | allowed | allowed |
| Ask WMI (`Win32_Process.Create`) to start a script that writes outside | not tried | blocked (access denied) |
| Ask Explorer over COM (two different objects) or `explorer.exe` to run it | not tried | blocked |
| Register a scheduled task (`schtasks` or the Task Scheduler COM API) | not tried | blocked: `C:\Windows\System32\Tasks` grants task creation to Authenticated Users, which the lock leaves out |
| A BITS download job with a "run when done" command | not tried | blocked (access denied) |

The first run of the test reported the delete as "blocked" because it checked the script's errors: the file was gone. Judge by the disk.

## Why

`WRITE_RESTRICTED` makes the restricting SIDs count only for write access, and `DELETE` is not part of a file's generic write rights; a delete needs `DELETE` on the file or `FILE_DELETE_CHILD` on its folder, which the user's own SID grants. OpenAI's Codex team describes the same token for their first Windows sandbox ("Building Codex Windows sandbox", 2026) and moved on from it.

Never add Authenticated Users (S-1-5-11) to the restricting SIDs to make something work: it is what lets any account create scheduled tasks and, on a data drive formatted with defaults, write anywhere on it.

## The token that held

- `CreateRestrictedToken(DISABLE_MAX_PRIVILEGE | LUA_TOKEN, ...)` with restricting SIDs: the logon SID (from `TokenGroups`, attributes `SE_GROUP_LOGON_ID`), Everyone `S-1-1-0`, BUILTIN\Users `S-1-5-32-545`, RESTRICTED `S-1-5-12` (HKCU grants it read), and your made-up SID.
- An inheritable allow entry for the made-up SID on each allowed folder (read, write, execute, delete; not "change permissions").
- A default DACL on the token that lets the user, the logon SID and the made-up SID use the events the program creates, then `CreateProcessAsUserW`.

## What runs under it, and what cannot

Works, with read-only allow entries for the made-up SID on the tool folders (`.rustup`, `.cargo`, the npm global folder, the pnpm store, `.gitconfig`) and `TEMP` pointed at a writable folder: Python, `git.exe` (its HTTPS uses OpenSSL), `cargo build` at full speed (a Tauri app built in 35 s locked, 40 s unlocked), pnpm (a package it lacks goes into a new store at the top of the writable area; the user's store is untouched), PowerShell (it drops to Constrained Language when `TEMP` is not writable), `nvidia-smi`. Git and Node also stat every parent folder, so each parent of the allowed folder needs "read attributes" for the made-up SID. Give it with `SetFileSecurityW` on that one folder: `SetNamedSecurityInfoW` re-walks every file below a folder whose DACL it sets, even for an entry that does not inherit. Inheritable grants on big folders are quick (66,000 files in 8 s).

Cannot, and no allow entry fixes it:

- **Node child processes** (and so any Node agent's shell tool, ripgrep, MCP servers): a new named pipe's default DACL is SYSTEM, Administrators, the owner (the user's SID) full and Everyone read, whatever the token's default DACL says. The restricted check needs a restricting SID that may write, and the user's SID cannot be one without opening every file the user owns. Widening the token's default DACL changed nothing.
- **Git Bash / MSYS2**: its runtime locks its shared memory and pipes to the user's SID ("couldn't create signal pipe" or "CreateFileMapping ..., Win32 error 5"). The Cygwin list had the same report in 2009.
- **Windows' own HTTPS (schannel)**: `AcquireCredentialsHandle` fails with `SEC_E_NO_CREDENTIALS` (`curl.exe`, cargo downloads, PowerShell web requests). Granting read on the certificate store did not help. Also open in Codex's issue tracker.
- **WMI queries**: `root\cimv2` grants Authenticated Users, which the lock leaves out.
- **Tauri apps at run time**: they find AppData through known folders, which ignore environment overrides.

Expect Windows Defender to quarantine the test program (`Behavior:Win32/Persistence.A!ml` after the scheduled-task attempt): escape attempts look like malware.
