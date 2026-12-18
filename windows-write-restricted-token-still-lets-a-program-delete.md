---
stack: [windows, security, sandbox, win32, agents]
kind: gotcha
last_verified: 2026-12-17
---

# A Windows write-restricted token still lets a program delete files: restrict every access instead

**One-liner:** to let an agent change files only in one folder, the usual Windows trick is a restricted token with `WRITE_RESTRICTED` plus an allow entry for a made-up SID on that folder. It blocks creating and changing files outside, but **deleting them still works**, and so does moving a file out into the allowed folder. A token without `WRITE_RESTRICTED`, whose restricting SIDs are the logon SID, Everyone, BUILTIN\Users, RESTRICTED and the made-up SID, held for every write, delete, move and permission change tried, and blocks reading the user's own files too.

*LLM Hub, a proof for locking a local agent to one projects folder, Windows 11, 2026-12-17. Each attempt was run twice, without the lock (it must change the disk, or the test proves nothing) and with it, and judged by what was on disk afterwards, not by the program's exit code.*

## What was measured

| Attempt from inside the lock | `WRITE_RESTRICTED` | Every access restricted |
|---|---|---|
| Create, append, rename, make a folder outside | blocked | blocked |
| **Delete a file or a folder tree outside** | **went through** | blocked |
| **Move a file from outside into the allowed folder** | **went through** | blocked |
| Change a file's permissions (`icacls /grant`) | blocked | blocked |
| Read a file in Documents | allowed | **blocked** |
| Write in the allowed folder | allowed | allowed |
| Ask WMI (`Win32_Process.Create`) or Explorer to start a script that writes outside | not tried | blocked |

The first run of the test reported the delete as "blocked" because it checked the script's errors: the file was gone. Judge by the disk.

## Why

`WRITE_RESTRICTED` makes the restricting SIDs count only for write access, and `DELETE` is not part of a file's generic write rights; a delete needs `DELETE` on the file or `FILE_DELETE_CHILD` on its folder, which the user's own SID grants. OpenAI's Codex team describes the same token for their first Windows sandbox ("Building Codex Windows sandbox", 2026) and moved on from it for other reasons (network control, slow permission changes on big folders).

## The token that held

- `CreateRestrictedToken(DISABLE_MAX_PRIVILEGE | LUA_TOKEN, ...)` with restricting SIDs: the logon SID (from `TokenGroups`, attributes `SE_GROUP_LOGON_ID`), Everyone `S-1-1-0`, BUILTIN\Users `S-1-5-32-545`, RESTRICTED `S-1-5-12` (HKCU grants it read), and your made-up SID.
- An inheritable allow entry for the made-up SID on each allowed folder (read, write, execute, delete; not "change permissions").
- A default DACL on the token that lets the user, the logon SID and the made-up SID use the pipes and events the program creates, then `CreateProcessAsUserW`.

## Not yet known

Whether compilers, package managers and Git keep working under it (they read caches in the user profile, which this token cannot read without more allow entries), and whether a scheduled task is a way out (the test was inconclusive). Expect Windows Defender to ask to upload the test scripts: escape attempts look like malware.
