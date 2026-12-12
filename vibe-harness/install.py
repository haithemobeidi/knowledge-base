#!/usr/bin/env python3
"""
install.py — Unified installer & real-world test sandbox builder for `vibe-harness`.

Modes:
  python vibe-harness/install.py --project <repo>       Bootstrap or sync `.vibe/`, `.claude/`, `.agents/` in a repo
  python vibe-harness/install.py --migrate <repo>       Dry-run v1/v2 -> vibe-harness migration (add `--apply` to execute)
  python vibe-harness/install.py --sandbox <dest_dir>   Create a ready-to-run Git project to test live in Claude Code or Antigravity
  python vibe-harness/install.py --global [--check]     Mirror the template work style for Antigravity (Claude Code gets it from install-global.py)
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


def install_global(check_only: bool = False) -> int:
    """One work style everywhere: the template's, which `install-global.py` already imports
    into ~/.claude/CLAUDE.md for Claude Code. This only mirrors it for Antigravity, and
    removes a duplicate block an earlier version of this installer may have added. It never
    touches ~/.claude/agents/: the template installs those (one writer: no writing agent)."""
    home = pathlib.Path.home()
    ws_path = HARNESS_ROOT.parent / "claude-project-template" / "global" / "WORK_STYLE.md"
    claude_md = home / ".claude" / "CLAUDE.md"
    agy_agents_md = home / ".gemini" / "config" / "AGENTS.md"
    claude_text = claude_md.read_text(encoding="utf-8") if claude_md.is_file() else ""
    c_ok = "kb-global:start" in claude_text and "WORK_STYLE.md" in claude_text
    agy_text = agy_agents_md.read_text(encoding="utf-8") if agy_agents_md.is_file() else ""

    if check_only:
        a_ok = MANAGED_START in agy_text and ws_path.read_text(encoding="utf-8").strip() in agy_text
        print(f"Claude Code global (template work style via install-global.py): {'OK' if c_ok else 'NOT INSTALLED'} ({claude_md})")
        print(f"Antigravity global (same work style): {'OK' if a_ok else 'NOT INSTALLED'} ({agy_agents_md})")
        return 0 if (c_ok and a_ok) else 1

    if MANAGED_START in claude_text and MANAGED_END in claude_text:
        pre, _, rest = claude_text.partition(MANAGED_START)
        _, _, post = rest.partition(MANAGED_END)
        claude_md.write_text(pre.rstrip() + "\n" + post.lstrip(), encoding="utf-8", newline="\n")
        print(f"Removed the duplicate vibe-harness block from `{claude_md}`.")
    if not c_ok:
        print("Claude Code: run `python claude-project-template/install-global.py` first; it imports the work style.")

    agy_agents_md.parent.mkdir(parents=True, exist_ok=True)
    agy_block = f"{MANAGED_START}\n{ws_path.read_text(encoding='utf-8').strip()}\n{MANAGED_END}\n"
    if MANAGED_START in agy_text and MANAGED_END in agy_text:
        pre, _, rest = agy_text.partition(MANAGED_START)
        _, _, post = rest.partition(MANAGED_END)
        agy_updated = pre.rstrip() + ("\n\n" if pre.strip() else "") + agy_block + post.lstrip()
    else:
        agy_updated = (agy_text.rstrip() + "\n\n" if agy_text.strip() else "") + agy_block
    agy_agents_md.write_text(agy_updated, encoding="utf-8", newline="\n")
    print(f"Antigravity: the template work style mirrored into `{agy_agents_md}`.")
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
    ap.add_argument("--global", dest="do_global", action="store_true", help="Mirror the template work style for Antigravity")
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
