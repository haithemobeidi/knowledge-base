#!/usr/bin/env python3
"""
install.py — Unified installer & real-world test sandbox builder for `vibe-harness`.

Modes:
  python vibe-harness/install.py --project <repo>       Bootstrap or sync `.vibe/`, `.claude/`, `.agents/` in a repo
  python vibe-harness/install.py --migrate <repo>       Dry-run v1/v2 -> vibe-harness migration (add `--apply` to execute)
  python vibe-harness/install.py --sandbox <dest_dir>   Create a ready-to-run Git project to test live in Claude Code or Antigravity
  python vibe-harness/install.py --global [--check]     Install slim WORK_STYLE + global subagents for Claude Code & Antigravity
"""

from __future__ import annotations

import argparse
import pathlib
import shutil
import subprocess
import sys

HARNESS_ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HARNESS_ROOT / "project" / ".vibe"))
from core import configure_utf8  # noqa: E402
from migrate_v2 import copy_harness_files, run_migration  # noqa: E402

MANAGED_START = "<!-- VIBE-HARNESS:START -->"
MANAGED_END = "<!-- VIBE-HARNESS:END -->"


def escape_claude_import_path(p: pathlib.Path) -> str:
    return p.resolve().as_posix().replace(" ", "\\ ")


def install_global(check_only: bool = False) -> int:
    home = pathlib.Path.home()
    ws_path = HARNESS_ROOT / "global" / "WORK_STYLE.md"
    escaped_ws = escape_claude_import_path(ws_path)
    claude_block = (
        f"{MANAGED_START}\n"
        f"# Knowledge Base root: {HARNESS_ROOT.parent.resolve().as_posix()}\n"
        f"@{escaped_ws}\n"
        f"{MANAGED_END}\n"
    )

    claude_md = home / ".claude" / "CLAUDE.md"
    agy_agents_md = home / ".gemini" / "config" / "AGENTS.md"

    if check_only:
        c_ok = claude_md.is_file() and escaped_ws in claude_md.read_text(encoding="utf-8")
        a_ok = agy_agents_md.is_file() and "Baton + Vault" in agy_agents_md.read_text(encoding="utf-8")
        print(f"Claude Code global: {'OK' if c_ok else 'NOT INSTALLED'} ({claude_md})")
        print(f"Antigravity global: {'OK' if a_ok else 'NOT INSTALLED'} ({agy_agents_md})")
        return 0 if (c_ok and a_ok) else 1

    # 1. Claude Code ~/.claude/CLAUDE.md + ~/.claude/agents/
    claude_md.parent.mkdir(parents=True, exist_ok=True)
    existing = claude_md.read_text(encoding="utf-8") if claude_md.is_file() else ""
    if MANAGED_START in existing and MANAGED_END in existing:
        pre, _, rest = existing.partition(MANAGED_START)
        _, _, post = rest.partition(MANAGED_END)
        updated = pre.rstrip() + ("\n\n" if pre.strip() else "") + claude_block + post.lstrip()
    else:
        updated = (existing.rstrip() + "\n\n" if existing.strip() else "") + claude_block
    claude_md.write_text(updated, encoding="utf-8", newline="\n")

    claude_agents = home / ".claude" / "agents"
    claude_agents.mkdir(parents=True, exist_ok=True)
    for agent_file in (HARNESS_ROOT / "global" / "agents").glob("*.md"):
        shutil.copy2(agent_file, claude_agents / agent_file.name)

    # 2. Antigravity ~/.gemini/config/AGENTS.md
    agy_agents_md.parent.mkdir(parents=True, exist_ok=True)
    agy_body = ws_path.read_text(encoding="utf-8")
    agy_existing = agy_agents_md.read_text(encoding="utf-8") if agy_agents_md.is_file() else ""
    agy_block = f"{MANAGED_START}\n{agy_body.strip()}\n{MANAGED_END}\n"
    if MANAGED_START in agy_existing and MANAGED_END in agy_existing:
        pre, _, rest = agy_existing.partition(MANAGED_START)
        _, _, post = rest.partition(MANAGED_END)
        agy_updated = pre.rstrip() + ("\n\n" if pre.strip() else "") + agy_block + post.lstrip()
    else:
        agy_updated = (agy_existing.rstrip() + "\n\n" if agy_existing.strip() else "") + agy_block
    agy_agents_md.write_text(agy_updated, encoding="utf-8", newline="\n")

    print(f"Installed global WORK_STYLE + agents into `{claude_md}` and `{agy_agents_md}`.")
    return 0


def bootstrap_project(repo: pathlib.Path, tracks: str = "", name: str = "") -> int:
    repo = repo.resolve()
    repo.mkdir(parents=True, exist_ok=True)
    copy_harness_files(repo)
    if not (repo / "AGENTS.md").is_file():
        shutil.copy2(HARNESS_ROOT / "project" / "AGENTS.md", repo / "AGENTS.md")
    if not (repo / "CLAUDE.md").is_file():
        shutil.copy2(HARNESS_ROOT / "project" / "CLAUDE.md", repo / "CLAUDE.md")
    cmd = [sys.executable, str(repo / ".vibe" / "vibe.py"), "--root", str(repo), "init"]
    if name:
        cmd.extend(["--name", name])
    if tracks:
        cmd.extend(["--tracks", tracks])
    subprocess.run(cmd, cwd=str(repo), check=True)
    print(f"Bootstrapped `vibe-harness` in `{repo}` (Claude Code + Antigravity ready).")
    return 0


def create_sandbox(dest: pathlib.Path) -> int:
    dest = dest.resolve()
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)

    subprocess.run(["git", "init", "-b", "main"], cwd=str(dest), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "vibe@local.test"], cwd=str(dest), check=True)
    subprocess.run(["git", "config", "user.name", "Vibe Sandbox"], cwd=str(dest), check=True)

    (dest / "prototypes").mkdir(parents=True, exist_ok=True)
    (dest / "docs").mkdir(parents=True, exist_ok=True)
    (dest / "package.json").write_text('{\n  "name": "vibe-mock-sandbox",\n  "version": "2.0.0-beta.1"\n}\n', encoding="utf-8")
    (dest / "docs" / "CODEBASE_INDEX.md").write_text(
        "# Codebase Index\n\n| Path | Description |\n|---|---|\n"
        "| `package.json` | App manifest and version |\n"
        "| `prototypes/redesign.html` | Interactive v2 redesign HTML mock |\n",
        encoding="utf-8",
    )
    (dest / "prototypes" / "redesign.html").write_text(
        "<!doctype html>\n<html lang=\"en\">\n<head>\n  <meta charset=\"utf-8\" />\n"
        "  <title>Desktop v2 Redesign Mock</title>\n"
        "  <style>\n    body { margin: 0; font-family: system-ui, sans-serif; display: flex; background: #0f1117; color: #f3f4f6; height: 100vh; }\n"
        "    aside { width: 240px; background: #161922; padding: 20px; border-right: 1px solid #262b38; }\n"
        "    main { flex: 1; padding: 32px; }\n  </style>\n</head>\n<body>\n"
        "  <aside><h2>Variant B Sidebar</h2><nav>Home · Library · Settings (TODO)</nav></aside>\n"
        "  <main><h1>Home Screen Mock</h1><p>Library & Home approved. Settings view is next.</p></main>\n"
        "</body>\n</html>\n",
        encoding="utf-8",
    )

    bootstrap_project(dest, name="VibeMockSandbox")
    (dest / "AGENTS.md").write_text(
        "# VibeMockSandbox — Agent Instructions\n\n"
        "## What This App Is\n- Sandbox test app for verifying `vibe-harness` in Claude Code and Antigravity.\n\n"
        "## Repository Map\n- `prototypes/redesign.html` — Interactive HTML mock for the v2 redesign.\n"
        "- `docs/CODEBASE_INDEX.md` — One-line file index enforced at `/end`.\n\n"
        "## Permanent Rules\n- UI mocks use dark palette (`#0f1117` canvas, `#161922` sidebar). No em-dashes in UI copy.\n",
        encoding="utf-8",
    )

    vibe_py = str(dest / ".vibe" / "vibe.py")
    # Seed an unrelated DECIDE item (D-110) in Vault to prove it does NOT hijack session start:
    subprocess.run(
        [sys.executable, vibe_py, "--root", str(dest), "defer", "DECIDE: Should v3 support custom webhook retries?", "--id", "D-110"],
        cwd=str(dest), check=True,
    )
    # Seed the active Redesign Mock Baton:
    subprocess.run(
        [
            sys.executable, vibe_py, "--root", str(dest), "save",
            "--goal", "Desktop v2 Redesign Mock",
            "--did", "Approved Home + Library layout with Variant B dark sidebar",
            "--next", "Add a clickable Settings view toggle inside `prototypes/redesign.html`",
            "--if-fails", "Keep Settings inline below Home if tab toggle needs extra JS",
            "--context", "User picked Variant B fixed 240px sidebar; rejected floating bottom pill",
            "--confirm", "Variant B's fixed sidebar is locked; Settings joins it, not a new layout",
            "--files", "prototypes/redesign.html",
        ],
        cwd=str(dest), check=True,
    )

    subprocess.run(["git", "add", "."], cwd=str(dest), check=True)
    subprocess.run(["git", "commit", "-m", "Session: seed redesign mock sandbox"], cwd=str(dest), check=True, capture_output=True)
    # Re-stamp checkpoint_commit to match initial commit:
    subprocess.run([sys.executable, vibe_py, "--root", str(dest), "save"], cwd=str(dest), check=True, capture_output=True)
    subprocess.run(["git", "add", ".vibe/batons/main.json"], cwd=str(dest), check=True)
    subprocess.run(["git", "commit", "-m", "Session: stamp initial baton"], cwd=str(dest), check=True, capture_output=True)

    print(f"Created live test sandbox at: {dest}")
    return 0


def main() -> None:
    configure_utf8()
    ap = argparse.ArgumentParser(description="Install or migrate vibe-harness")
    ap.add_argument("--project", help="Bootstrap or update vibe-harness in a repository")
    ap.add_argument("--tracks", default="", help="Optional tracks spec for --project")
    ap.add_argument("--name", default="", help="Optional project name for --project")
    ap.add_argument("--migrate", help="Migrate an existing v1/v2 repo (dry-run unless --apply)")
    ap.add_argument("--apply", action="store_true", help="Apply migration when used with --migrate")
    ap.add_argument("--sandbox", help="Create a ready-to-test Git sandbox directory")
    ap.add_argument("--global", dest="do_global", action="store_true", help="Install global WORK_STYLE + subagents")
    ap.add_argument("--check", action="store_true", help="Check global installation status")
    args = ap.parse_args()

    if args.do_global or args.check:
        sys.exit(install_global(check_only=args.check))
    if args.project:
        sys.exit(bootstrap_project(pathlib.Path(args.project), tracks=args.tracks, name=args.name))
    if args.migrate:
        res = run_migration(pathlib.Path(args.migrate), apply=args.apply)
        mode = "APPLIED" if args.apply else "DRY RUN (add --apply to execute)"
        print(f"[{mode}] Tracks={res['tracks']} | Vault={res['vault_total']} ({res['vault_decide']} DECIDE, {res['vault_parked']} parked) | Lessons={res['lessons']}")
        sys.exit(0)
    if args.sandbox:
        sys.exit(create_sandbox(pathlib.Path(args.sandbox)))
    ap.print_help()


if __name__ == "__main__":
    main()
