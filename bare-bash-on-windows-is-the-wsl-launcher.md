---
stack: [windows, git-bash, rust, tokio, process, llm, agents]
kind: gotcha
last_verified: 2026-12-16
---

# A bare `bash` on Windows is the WSL launcher, and killing Git Bash leaves its programs running

**One-liner:** an app that spawns `bash` on Windows gets `C:\Windows\System32\bash.exe`, which only starts WSL. With no Linux distro installed every command fails with `execvpe(/bin/bash) failed: No such file or directory`. Find Git's own `bash.exe` by path, and hold what it starts in a job object, because neither killing `bash.exe` nor `taskkill /T` ends it.

*Found 2026-12-16 in LLM Hub (Tauri), whose local models run shell commands. Each claim below was tested on Windows 11 with Git for Windows.*

## Why the wrong bash wins

`where.exe bash` lists `System32\bash.exe`, then `WindowsApps\bash.exe`, and nothing from Git: the Git installer puts only `<Git>\cmd` on the PATH, and that folder has `git.exe` but no `bash.exe`. Docker Desktop's own WSL distro does not help; it has no `/bin/bash`.

**The fix:** find `git.exe` on the PATH and use `<Git>\bin\bash.exe` beside it, then fall back to `%ProgramFiles%\Git` and `%LOCALAPPDATA%\Programs\Git`. Never fall back to a bare `bash`; say that Git for Windows is missing. Use `bin\bash.exe`, not `usr\bin\bash.exe`: the first puts `ls`, `grep`, `curl` and `git` on the PATH even when the app was started with a bare Windows one.

## Stopping a command

`bin\bash.exe` is a launcher that starts `usr\bin\bash.exe`, which starts the program through a helper that exits at once. The program's recorded parent is therefore gone:

- killing the child you spawned (tokio's `kill_on_drop`) ends only the launcher;
- `taskkill /T /F /PID <launcher>` reported three processes ended, and `sleep.exe` was still running.

**The fix:** put the child in a Windows **job object** right after spawning (`CreateJobObjectW`, `AssignProcessToJobObject`) and call `TerminateJobObject` on cancel or timeout. Do **not** set `KILL_ON_JOB_CLOSE` if the command may open an app or a server for the user: those must outlive the command that started them.

## Four traps beside it

- **A timeout that never fires.** Reading stdout to its end and only then putting the time limit on `wait()` means a hung command is never timed out. Put the limit on the wait, and read both streams at the same time (reading one to its end first can also deadlock).
- **A program left running holds the pipe open.** After the command exits, give the readers a short grace (500 ms) and return, or opening an app blocks the reply until the app closes.
- **Windows tools do not write UTF-8 into a pipe.** Rust's `read_to_string` fails on the first such byte, and if the error is ignored the output reads as empty. Read bytes and convert lossily. Set `PYTHONIOENCODING=utf-8`, or Python crashes on an emoji.
- **Windows `/flags` get rewritten as paths** by Git Bash: write `tasklist //v`, or go through `powershell -NoProfile -Command '...'`.

For an LLM's shell, say in its instructions which machine and shell it is on. Told it was on a Linux laptop, a model on a Windows PC answered the broken shell with `getent passwd`.

Related: `a-path-safety-check-fails-open-on-the-other-os.md` (fix this before switching the shell on), `host-a-coding-agent-in-your-app-over-acp.md`.
