#!/usr/bin/env python3
r"""
Install the global layer of the session protocol on THIS machine.

What it does (idempotent — rerun after every Knowledge Base pull):

  1. Writes a managed block into ~/.claude/CLAUDE.md that @imports
        <KB>/claude-project-template/global/WORK_STYLE.md
        <KB>/claude-project-template/global/PROTOCOL_ENTRY.md
     records the KB clone's path, and NAMES (inside a fenced code block, which
     Claude Code does not import)
        <KB>/claude-project-template/global/PROTOCOL.md
     Claude Code loads ~/.claude/CLAUDE.md into every session on this machine,
     in every repo, so what it imports is paid everywhere: the work style
     applies everywhere, the entry is short (when the protocol applies, how to
     integrate it, what to do when the rules are missing), and the rules
     themselves reach a protocol project only, through its start hook
     (`.claude/scripts/protocol-rules.py`), which reads them from the path
     named here. Until 2026-11-18 PROTOCOL.md was imported here too, and every
     session in every repo carried it. Because these are imports and a path,
     a `git pull` of the KB updates them live. Anything you wrote in
     ~/.claude/CLAUDE.md outside the markers is left untouched.

  2. Copies global/commands/start.md and end.md into ~/.claude/commands/
     (slash commands cannot be imported, only copied). A project that ships
     its own .claude/commands/start.md keeps winning — Claude Code prefers
     project-level commands — which is what lets un-migrated projects keep
     their old commands untouched.

  3. Copies global/agents/*.md (the `tester` and `kb` subagents) into ~/.claude/agents/.
     Claude Code reads user-level subagents from there in every project;
     a project's own .claude/agents/<name>.md wins on a name clash.

  4. Copies global/skills/<skill>/ (SKILL.md plus its bundled files, e.g. the
     `social-posts` video builder) into ~/.claude/skills/<skill>/. Skills,
     like commands, cannot be imported, only copied.

Usage:
    python install-global.py            # install / refresh
    python install-global.py --check    # report state, exit 1 if missing or stale
    python install-global.py --uninstall

Paths are written with forward slashes, and in an @import every space is
escaped as `\ `. This docstring used to say Claude Code accepts absolute Windows
paths with spaces in @imports without quoting. It does not: it ends the path at
the first unescaped space and skips a path it cannot open, without a word.
Measured 2026-11-18 on a machine whose clone sits under `…/Vibe Projects/
Knowledge Base`: with the lines written since 2026-09 a session saw the import
line and never the file; with `\ ` it quoted both imported files. `--check`
compared text, so it said OK the whole time. The rules path inside the code
block is left unescaped on purpose: it is a path for scripts and readers, not
an import.
"""

from __future__ import annotations

import hashlib
import pathlib
import shutil
import sys

START = "<!-- kb-global:start — managed by claude-project-template/install-global.py; do not edit inside -->"
END = "<!-- kb-global:end -->"

TEMPLATE_DIR = pathlib.Path(__file__).resolve().parent
KB_ROOT = TEMPLATE_DIR.parent
CLAUDE_DIR = pathlib.Path.home() / ".claude"
CLAUDE_MD = CLAUDE_DIR / "CLAUDE.md"
IMPORTS = ("global/WORK_STYLE.md", "global/PROTOCOL_ENTRY.md")
# Named, not imported: the projects' scripts find the KB by this exact line
# (`^@…/global/PROTOCOL.md$`, unchanged since 2026-09 so that scripts in projects
# not yet synced keep finding it), and a session reads the file from here.
RULES = "global/PROTOCOL.md"
FENCE = "```"
COMMANDS = ("start.md", "end.md")
AGENTS = ("tester.md", "kb.md")
SKILLS = tuple(
    sorted(str(p.relative_to(TEMPLATE_DIR / "global" / "skills")).replace("\\", "/")
           for p in (TEMPLATE_DIR / "global" / "skills").rglob("*") if p.is_file())
) if (TEMPLATE_DIR / "global" / "skills").exists() else ()


def fwd(p: pathlib.Path) -> str:
    return str(p).replace("\\", "/")


def managed_block() -> str:
    lines = [
        START,
        "# Global rules — imported live from the Knowledge Base clone on this machine",
        f"Knowledge Base clone on this machine: `{fwd(KB_ROOT)}` (pull it before writing lessons; it never rides a project commit).",
        "",
    ]
    lines += [import_line(rel) for rel in IMPORTS]
    lines += [
        "",
        "The session protocol's rules: delivered to a protocol project by its own start hook, never imported "
        "here. Read the file named below whole when the entry says to.",
        FENCE,
        rules_line(),
        FENCE,
    ]
    lines.append(END)
    return "\n".join(lines) + "\n"


def import_line(rel: str) -> str:
    r"""An @import Claude Code will actually follow. Its parser ends a path at the
    first space unless the space is escaped (`\ `), and a path it cannot open
    is skipped without a word."""
    return "@" + fwd(TEMPLATE_DIR / rel).replace(" ", "\\ ")


def rules_line() -> str:
    return f"@{fwd(TEMPLATE_DIR / RULES)}"


def rules_named_not_imported(text: str) -> tuple[bool, bool]:
    """(named inside a fence, imported outside one) for the rules line."""
    named = imported = False
    fence = ""
    for line in text.splitlines():
        s = line.strip()
        if s.startswith(("```", "~~~")):  # the same rule as protocol_config._import_lines
            fence = "" if fence == s[:3] else (fence or s[:3])
            continue
        if line.strip() == rules_line():
            if fence:
                named = True
            else:
                imported = True
    return named, imported


def sha(path: pathlib.Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    except OSError:
        return ""


def current_text() -> str:
    try:
        return CLAUDE_MD.read_text(encoding="utf-8")
    except OSError:
        return ""


def strip_block(text: str) -> str:
    if START in text and END in text:
        a = text.index(START)
        b = text.index(END) + len(END)
        text = text[:a].rstrip("\n") + ("\n\n" if text[:a].strip() else "") + text[b:].lstrip("\n")
    return text


def status() -> tuple[bool, list[str]]:
    problems: list[str] = []
    text = current_text()
    if START not in text or END not in text:
        problems.append("~/.claude/CLAUDE.md has no managed block")
    else:
        for rel in IMPORTS:
            if import_line(rel) not in text:
                problems.append(f"import missing or points elsewhere: {rel}")
        named, imported = rules_named_not_imported(text)
        if imported:
            problems.append("PROTOCOL.md is still listed as an import (an install from before 2026-11-18)")
        elif not named:
            problems.append("the rules path (global/PROTOCOL.md, in a code block) is missing or points elsewhere")
    for rel in IMPORTS + (RULES,):
        if not (TEMPLATE_DIR / rel).exists():
            problems.append(f"template file missing: {rel}")
    for kind, names in (("commands", COMMANDS), ("agents", AGENTS), ("skills", SKILLS)):
        for name in names:
            src = TEMPLATE_DIR / "global" / kind / name
            dst = CLAUDE_DIR / kind / name
            if not dst.exists():
                problems.append(f"~/.claude/{kind}/{name} not installed")
            elif sha(src) != sha(dst):
                problems.append(f"~/.claude/{kind}/{name} is stale (rerun install)")
    return not problems, problems


def install() -> None:
    CLAUDE_DIR.mkdir(parents=True, exist_ok=True)
    text = strip_block(current_text())
    new = (text.rstrip("\n") + "\n\n" if text.strip() else "") + managed_block()
    CLAUDE_MD.write_text(new, encoding="utf-8")
    print(f"wrote   {fwd(CLAUDE_MD)}  (managed block with {len(IMPORTS)} imports and the rules path)")
    for kind, names in (("commands", COMMANDS), ("agents", AGENTS), ("skills", SKILLS)):
        (CLAUDE_DIR / kind).mkdir(parents=True, exist_ok=True)
        for name in names:
            src = TEMPLATE_DIR / "global" / kind / name
            dst = CLAUDE_DIR / kind / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            print(f"copied  {fwd(dst)}")
    print("\nInstalled. Restart any open Claude Code session to pick it up. After each `git pull` of the "
          "Knowledge Base, rerun this script so the command, agent and skill copies refresh (the imports are already live).")


def uninstall() -> None:
    text = current_text()
    if START in text:
        CLAUDE_MD.write_text(strip_block(text), encoding="utf-8")
        print(f"removed managed block from {fwd(CLAUDE_MD)}")
    for kind, names in (("commands", COMMANDS), ("agents", AGENTS), ("skills", SKILLS)):
        for name in names:
            dst = CLAUDE_DIR / kind / name
            if dst.exists():
                dst.unlink()
                print(f"removed {fwd(dst)}")
                if kind == "skills" and dst.parent != CLAUDE_DIR / kind and not any(dst.parent.iterdir()):
                    dst.parent.rmdir()
    print("Uninstalled. Projects that carry their own .claude/commands/ or .claude/agents/ are unaffected.")


def main() -> None:
    if "--uninstall" in sys.argv:
        uninstall()
        return
    if "--check" in sys.argv:
        ok, problems = status()
        if ok:
            print(f"install-global: OK — global rules installed from {fwd(TEMPLATE_DIR)}")
            sys.exit(0)
        print("install-global: NOT current")
        for p in problems:
            print(f"  - {p}")
        print(f"Fix: python \"{fwd(TEMPLATE_DIR / 'install-global.py')}\"")
        sys.exit(1)
    install()


if __name__ == "__main__":
    main()
