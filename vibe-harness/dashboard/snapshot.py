#!/usr/bin/env python3
"""
snapshot.py: a read-only picture of every project's work, for the board.

Writes nothing anywhere: it reads files and runs read-only git commands.

Where each project's data comes from:
  - a harness project (`.vibe/config.json`): its `.vibe/vault.jsonl` and `.vibe/batons/*.json`,
    structured fields only, nothing parsed from prose; shown as it WILL be once the changes
    waiting in its board outbox are applied (the engine's own `board_outbox.preview`, so the
    board and a session can never disagree on what a change does), each such item marked
    as waiting. Items closed in the last 14 days stay visible, so a fix can be seen to land;
  - a protocol project not yet moved (`.claude/protocol.json`): the SAME parser the move uses
    (`migrate_v2.parse_ledger_to_vault` and `parse_state_and_handoffs`), run dry, so a project
    shows the same items before and after it moves. Read-only on the board until it moves;
  - the Knowledge Base itself (no ledger): its NEXT ACTION and newest handoff only.

Usage: python snapshot.py [--root <folder holding the projects>] [--out <file.json>]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys
from typing import Any

HARNESS_ROOT = pathlib.Path(__file__).resolve().parent.parent
KB_ROOT = HARNESS_ROOT.parent
sys.path.insert(0, str(HARNESS_ROOT))
import migrate_v2  # noqa: E402  (also puts the harness engine on the path)
import board_outbox  # noqa: E402
from core import configure_utf8, git_run, load_config, read_jsonl  # noqa: E402

BATON_FIELDS = ("active_goal", "next_step", "status", "last_did", "if_fails", "confirm", "blockers", "picks", "pings", "ephemeral_context")
DONE_DAYS = 14  # how long a closed item stays on the board


def _commit_time(repo: pathlib.Path, rev: str = "HEAD") -> str:
    rc, out = git_run(repo, "log", "-1", "--format=%cI", rev)
    return out.strip() if rc == 0 else ""


def activity(repo: pathlib.Path) -> dict[str, Any]:
    rc, n = git_run(repo, "rev-list", "--count", "--since=30.days", "HEAD")
    return {"last_commit": _commit_time(repo), "commits_30d": int(n) if rc == 0 and n.strip().isdigit() else 0}


def _item(project: str, r: dict[str, Any], picked: list[str] | None = None) -> dict[str, Any]:
    return {
        "p": project,
        "id": str(r.get("id", "")),
        "tracks": [t for t in str(r.get("track", "")).split("/") if t],
        "kind": r.get("kind") or "task",
        "status": r.get("status") or "open",
        "title": r.get("title", ""),
        "body": r.get("body", ""),
        "until": r.get("until", ""),
        "created": r.get("created_at", ""),
        "updated": r.get("updated_at", ""),
        "resolution": r.get("resolution", ""),
        "picked": picked or [],  # the tracks whose next session starts with it
        "waiting": list(r.get("_waiting") or []),  # ids of board requests not yet applied
        "new": bool(r.get("_new")),  # exists only as a waiting request so far
    }


def _now(project: str, track: str, b: dict[str, Any], updated: str) -> dict[str, Any]:
    card = {"p": project, "track": track, "updated": updated}
    for k in BATON_FIELDS:
        v = b.get(k)
        if v:
            card[k] = v
    return card


def harness_project(repo: pathlib.Path, known_activity: dict[str, Any] | None = None) -> dict[str, Any]:
    """`known_activity`: the project's git activity when the caller already has it. Without
    it this is the only part of a harness project's read that starts another program."""
    cfg, _ = load_config(repo)
    name = cfg.get("project_name") or repo.name
    tracks = [str(t["name"]).lower() for t in cfg.get("tracks") or []] or ["main"]
    rows, batons, waiting = board_outbox.preview(repo, cfg, read_jsonl(repo / ".vibe" / "vault.jsonl"))
    picked: dict[str, list[str]] = {}
    now = []
    for t in tracks:
        b = batons.get(t)
        for vid in b.get("picks") or []:
            picked.setdefault(str(vid).upper(), []).append(t)
        if (repo / ".vibe" / "batons" / f"{t}.json").is_file():
            now.append(_now(name, t, b, b.get("updated_at", "")))
    cutoff = (dt.date.today() - dt.timedelta(days=DONE_DAYS)).isoformat()
    items = [
        _item(name, r, picked.get(str(r.get("id", "")).upper()))
        for r in rows
        if r.get("status") != "done" or r.get("_waiting") or str(r.get("updated_at", "")) >= cutoff
    ]
    return {
        "name": name, "source": "vault", "tracks": tracks, **(known_activity or activity(repo)), "items": items, "now": now,
        "can_act": True,
        # A project whose own copy of the engine predates the outbox can be asked, but nothing there applies it yet.
        "engine": (repo / ".vibe" / "board_outbox.py").is_file(),
        "waiting": waiting,
        "skipped": board_outbox.recent_skips(repo),
    }


def ledger_project(repo: pathlib.Path, source: str = "ledger") -> dict[str, Any]:
    cfg = migrate_v2.convert_protocol_json(repo)
    name = repo.name
    docs = repo / "docs"
    rows = migrate_v2.parse_ledger_to_vault(migrate_v2.read_text(docs / "SESSION_LEDGER.md"), cfg)
    batons, _ = migrate_v2.parse_state_and_handoffs(
        repo, migrate_v2.read_text(docs / "CURRENT_STATE.md"), migrate_v2.read_text(docs / "HANDOFF_LOG.md"), cfg, ""
    )
    now = []
    for t, b in batons.items():
        if not (b.get("next_step") or b.get("last_did") or b.get("active_goal")):
            continue
        updated = _commit_time(repo, b["checkpoint_commit"]) if b.get("imported") else _commit_time(repo)
        now.append(_now(name, t, b, updated))
    tracks = list(batons.keys())
    return {
        "name": name, "source": source, "tracks": tracks, **activity(repo), "items": [_item(name, r) for r in rows], "now": now,
        "can_act": False, "engine": False, "waiting": [], "skipped": [],
    }


def discover(root: pathlib.Path) -> list[tuple[str, pathlib.Path]]:
    found: list[tuple[str, pathlib.Path]] = []
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        if (d / ".vibe" / "config.json").is_file():
            found.append(("vault", d))
        elif (d / ".claude" / "protocol.json").is_file():
            found.append(("ledger", d))
    if KB_ROOT.resolve() not in {p.resolve() for _, p in found} and (KB_ROOT / "docs" / "CURRENT_STATE.md").is_file():
        found.append(("state", KB_ROOT))
    return found


def project(kind: str, repo: pathlib.Path) -> dict[str, Any]:
    return harness_project(repo) if kind == "vault" else ledger_project(repo, kind)


def snapshot(root: pathlib.Path) -> dict[str, Any]:
    projects, errors = [], []
    for kind, repo in discover(root):
        try:
            projects.append(project(kind, repo))
        except Exception as exc:  # one broken project must not blank the board
            errors.append({"project": repo.name, "error": f"{type(exc).__name__}: {exc}"})
    return {"built": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "projects": projects, "errors": errors}


def main() -> None:
    configure_utf8()
    ap = argparse.ArgumentParser(description="Read-only snapshot of every project's work for the board")
    ap.add_argument("--root", default=str(KB_ROOT.parent), help="folder that holds the project checkouts")
    ap.add_argument("--out", help="write the JSON here (default: print a summary only)")
    a = ap.parse_args()
    snap = snapshot(pathlib.Path(a.root))
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8", newline="\n")
    for p in snap["projects"]:
        print(f"{p['name']:<36} {p['source']:<6} items={len(p['items']):>3} now={len(p['now'])} 30d={p['commits_30d']} waiting={len(p['waiting'])}")
    for e in snap["errors"]:
        print(f"ERROR {e['project']}: {e['error']}")


if __name__ == "__main__":
    main()
