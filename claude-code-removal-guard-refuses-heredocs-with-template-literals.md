---
stack: [claude-code, shell]
kind: gotcha
last_verified: 2026-12-03
---

# Claude Code can refuse a harmless heredoc edit when the script holds JS template literals

**One-liner:** a shell heredoc that rewrote a source file was refused by Claude Code's removal guard because the script text contained JavaScript template literals (a dollar sign followed by braces), which the guard cannot prove are not shell expansions that delete something. Edit code that contains template literals with the file-edit tool, or write the script to a file and run it, rather than inlining it in a heredoc.

*Playmoir desktop, 2026-12-03.*

## Why

The guard reads the command before it runs. `${...}` inside an unquoted heredoc is shell syntax, and even inside a quoted one (`<<'EOF'`) the guard may not be able to tell, so it errs toward refusing. A quoted heredoc fed to Python is usually accepted; one with template literals in the payload sometimes is not.
