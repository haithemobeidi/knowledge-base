---
stack: [agents, windows, rust, filesystem, shell]
kind: technique
last_verified: 2026-12-23
---

# Send an agent's `rm` to the Recycle Bin: hard-link the files aside before the command, recycle what is gone after

**One-liner:** instead of replacing `rm` with a shim, read the files a command is about to delete, give each a second name (a hard link) in a folder of your own on the same drive, let the command run, and when the reply ends put back what is really gone and recycle it from its original place. Instant, takes no space, works for any agent whose commands you see first, and lets the approval box count the files.

*LLM Hub, Windows 11, Rust, 2026-12-23. Tried with real Claude Code and local-agent deletes on two drives, with Stop, and with the app closed mid-reply. Two independent reviews found eleven ways the first version could lose files; those are the traps below. The Linux half (`gio trash`) is written, not run.*

## Why not a shim

You don't own every agent's shell, `/bin/rm` walks past it, and a shim can't tell you beforehand how many files it will take.

## The order that survives a crash

1. Write a note (JSON: the folder, the original paths), then link the files into that folder.
2. Ask, if the rules say so. On a no, drop the links. On a yes, link again: the box may have been open a while.
3. When the reply ends: original gone → rename the kept file back, then recycle it from there, so Restore knows its place. Still there → drop the link.
4. At the app's start, finish any notes left over.

`SHFileOperationW` with `FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_NOERRORUI | FOF_SILENT`, on a thread with COM initialised, one path list ending in two zeros.

## Traps

- **Only "not found" means gone.** A drive that is away or a file that can't be read also fails to open; treating that as "nothing kept" deletes the only copy.
- **Windows deletes for real, silently,** when something is too big for the bin or the drive has none. Add `FOF_WANTNUKEWARNING`, and check `GetDriveType` first: sticks and network drives have no bin.
- **The note is a file on disk, and its folder gets removed in the end.** Accept only a folder in one of your known places that carries the note's own name and is not a link.
- **Don't walk into your own folder.** Deleting a drive's root, or your own data folder, links the links into themselves. Compare paths without regard to case on Windows.
- **A hard link can't cross drives.** Keep a folder per drive, with a copy as fallback; going back, a rename can't cross either.
- **After a restart the user may have written a new file with that name.** Put the old one beside it under another name.
- **A stopped command can still be deleting.** Wait a few seconds after Stop, and look once more later at what was still there.
- **Skip what a build makes again** (`node_modules`, `target`), only as real folders, never inside `.git` (a branch can be called `build/x`), after resolving `..`, and say so in the box.
- **`git clean`'s list:** `git ls-files --others --directory -z`, with `--exclude-standard` unless `-x`; set `core.fsmonitor=false`, because a project's settings can name a program to run.

Not covered, and worth telling the user: scripts and programs that delete by themselves, and git putting files back to a commit.
