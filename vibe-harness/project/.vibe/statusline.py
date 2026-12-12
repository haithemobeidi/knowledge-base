#!/usr/bin/env python3
"""
statusline.py — One line for Claude Code's status bar: track | branch | tree | vault.
  desktop | main | clean | 7 bugs, 1 your call, 10 tasks, 27 parked
Receives the session JSON on stdin (`workspace.current_dir`). Must stay fast:
two short git calls, never a fetch.
"""

from __future__ import annotations

import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from vault_ops import vault_count_line  # noqa: E402
from core import (  # noqa: E402
    configure_utf8,
    find_project_root,
    git_run,
    is_multi_track,
    load_config,
    read_jsonl,
)


def main() -> None:
    configure_utf8()
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except (OSError, ValueError):
        data = {}
    cwd = str((data.get("workspace") or {}).get("current_dir") or data.get("cwd") or "").strip()
    root = find_project_root(cwd or None)
    cfg, _ = load_config(root)

    track = ""
    last = root / ".vibe" / ".local" / "last_session.json"
    if last.is_file():
        try:
            track = str(json.loads(last.read_text(encoding="utf-8")).get("track") or "")
        except (OSError, ValueError):
            track = ""
    if not is_multi_track(cfg):
        track = track or "main"

    _, branch = git_run(root, "rev-parse", "--abbrev-ref", "HEAD", timeout=3)
    _, status = git_run(root, "status", "--porcelain", timeout=3)
    dirty = len([ln for ln in status.splitlines() if ln.strip()])
    tree = "clean" if dirty == 0 else f"{dirty} dirty"

    counts = vault_count_line(read_jsonl(root / ".vibe" / "vault.jsonl"), track if is_multi_track(cfg) else None)
    parts = [track or "no track yet", branch.strip() or "?", tree]
    if counts:
        parts.append(counts)
    sys.stdout.write(" | ".join(parts))


if __name__ == "__main__":
    main()
