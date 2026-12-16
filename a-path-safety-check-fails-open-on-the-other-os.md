---
stack: [rust, windows, linux, security, llm, agents]
kind: gotcha
last_verified: 2026-12-16
---

# A path safety check written on one OS fails open on the other, and quotes and variables open it on both

**One-liner:** "is this path inside the project?" decided which AI-written commands ran without asking. Written and tested on Linux, it treated every path it did not recognise as a relative name, and a relative name counted as inside. On Windows that made `rm -rf /c/Users/<name>` safe to run unasked; on Linux the same hole let `rm -rf "/etc"` and `rm -rf $HOME` through. When a target cannot be judged, ask.

*Found 2026-12-16 in LLM Hub while repairing its Windows shell. The shell had never worked there, which is the only reason nothing was deleted: the fix for the shell would have switched the hole on.*

## How it failed

The check was Rust's `Path::is_relative()` plus `starts_with(root)`.

| Command | What the check saw | Verdict |
|---|---|---|
| `rm -rf /c/Users/me` on Windows | no drive letter, so "relative" | inside, runs |
| `rm -rf "/etc"` on either | a name starting with a quote mark, so "relative" | inside, runs |
| `rm -rf $HOME` on either | a name starting with `$`, so "relative" | inside, runs |
| `rm -rf <project>/../other` | starts with the project's path | inside, runs |
| `cd /etc && rm -rf nginx` | `nginx` is relative | inside, runs |

The Windows row showed up as failing tests; the others were read from the code and are now tests.

A second fault hid behind it: commands did not run in the folder the check compared against, so even a truly relative path could mean a different file.

**The warning had been there for months.** Nine tests failed on Windows and were filed as one known gap, "the shell is broken". Five of the nine were this check's own tests. Read what each failing test is about before giving a group of them one cause.

## The fix

1. **Split the command as the shell does**: quotes, `;` `|` `&&`, redirects, `$( )` and backticks. Splitting on spaces breaks on the first quoted path.
2. **Bring paths to one form before comparing.** On Windows `C:\x`, `C:/x` and `/c/x` are one folder and letter case does not count. A leading `/` is absolute on every OS.
3. **Anything that cannot be judged asks:** a `$`, `~user`, a `..`, a relative path after a `cd` out of the project.
4. **Run the command in the same folder the check used.**
5. **Compare with a trailing separator**, so `App-old` is not inside `App`.
6. Look past wrappers: `env`, `timeout 5`, `then`, `bash -c "…"`, `xargs rm`, `find -delete`, `curl … | bash`, and on Windows `powershell -Command` and `cmd /c`.

Write each row above as a test, and run the tests on every OS the app runs on. A check like this catches mistakes, not attacks: it cannot see inside a script it did not write.

Related: `bare-bash-on-windows-is-the-wsl-launcher.md`, `first-build-on-a-second-os.md`, `negative-control-before-trusting-a-probe.md`.
