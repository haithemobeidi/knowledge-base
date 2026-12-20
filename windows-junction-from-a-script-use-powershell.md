---
stack: [windows, git-bash, powershell, node]
kind: gotcha
last_verified: 2026-12-20
---

# Make and remove a Windows junction from a script with PowerShell, not `cmd /c mklink` from Git Bash

**One-liner:** `cmd //c mklink /J "D:\path\link" "C:\path\target"` run from Git Bash failed with "Parameter format not correct": the quoting does not survive the hand-off from MSYS to cmd. In PowerShell, `New-Item -ItemType Junction -Path <link> -Target <target>` works without admin, and `[System.IO.Directory]::Delete('<link>')` removes only the link.

*LLM Hub, 2026-12-20, Windows 11: typechecking a git clone that had no `node_modules` by linking the real checkout's `node_modules` into it for one run (`node <real>/node_modules/typescript/bin/tsc --noEmit -p <clone>/tsconfig.json`), then removing the link. The real `node_modules` was intact afterwards, and the clone left no trace.*

## Notes

- **Remove the link, not what it points at.** `[System.IO.Directory]::Delete(path)` without the recursive flag deletes a junction and refuses a real folder that has anything in it, so a wrong path fails instead of emptying something. Do not risk a recursive delete (`rm -r`, `Remove-Item -Recurse`) on a junction: a tool that follows it can empty the target.
- **Why link instead of install:** the clone stays a clean copy of the repository (nothing to download, nothing new in `git status`), and the typecheck runs against exactly the packages the real checkout uses.

## Related
- [[bare-bash-on-windows-is-the-wsl-launcher]]: another Windows trap in shell hand-offs.
