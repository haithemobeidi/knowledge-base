---
stack: [bash, shell, python, agents, windows]
kind: gotcha
last_verified: 2026-12-02
---

# Inline code passed through a shell layer gets mangled: write the script to a file and run it

**One-liner:** a Python script passed inline (`python - <<'EOF' … EOF` inside a `bash -c` command, or a heredoc holding escapes) broke three times in one session. A `'` in the Python ended bash's own quoting ("unexpected EOF while looking for matching `''"), and a `'\\n'` meant to match a file's `\n` reached Python one escape level off, so an exact-match replace found nothing (only an `assert s.count(a) == 1` caught it). Writing the script to a file with the editor and running `python path/to/script.py` fixed all three. Any inline script with backslash escapes, nested quotes or more than a dozen lines belongs in a file.

*Playmoir, 2026-11-29: an agent patching a dozen files through the Bash tool on Windows (Git Bash).*

## Why it happens

Each layer (the tool's command string, bash's parser, the heredoc's quoting, Python's string literals) has its own escaping rules, and the code has to survive all of them. A quoted heredoc (`<<'EOF'`) passes its text literally, which is what you want, until the heredoc itself sits inside another quoted string. Then the outer layer sees the inner quotes first.

## The habits that held

- Write patch scripts to a scratch file, then run them. The editor writes the bytes exactly.
- Make every exact-match edit assert that it matched once (`assert s.count(old) == 1`), so a mangled pattern fails loudly instead of doing nothing.
- For a one-word or one-line change, use the editor's replace tool, not a script.
- **Never write a file that holds regex or backslashes through a heredoc or `printf`.** On Git Bash (Nuveen, 2026-10-05) a Python regex's `\b` and `\2` landed in the file as the bytes 0x08 and 0x02, and `printf` turned `tools\run_month.py` into a carriage return. Nothing failed until the code misbehaved. Write such files with the editor's write tool.

## Related

- [[powershell-51-utf8-no-bom-string-breakage]]: the PowerShell and JSON version of the same mangling.
- [[js-replace-string-dollar-patterns]]: `$&` in a JavaScript replacement string, another layer's escapes.
