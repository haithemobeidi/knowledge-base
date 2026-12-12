#!/usr/bin/env python3
"""
snapshot.py: a read-only picture of every project's work, for the board.

Writes nothing anywhere: it reads files and runs read-only git commands.

Where each project's data comes from:
  - a harness project (`.vibe/config.json`): its `.vibe/vault.jsonl` and `.vibe/batons/*.json`,
    structured fields only, nothing parsed from prose;
  - a protocol project not yet moved (`.claude/protocol.json`): the SAME parser the move uses
    (`migrate_v2.parse_ledger_to_vault` and `parse_state_and_handoffs`), run dry, so a project
    shows the same items before and after it moves;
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
import migrate_v2  # noqa: E402  (also puts the harness core on the path)
from core import configure_utf8, git_run  # noqa: E402

BATON_FIELDS = ("active_goal", "next_step", "status", "last_did", "if_fails", "confirm", "blockers", "pings", "ephemeral_context")


def _read_jsonl(p: pathlib.Path) -> list[dict[str, Any]]:
    if not p.is_file():
        return []
    rows = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            try:
                rows.append(json.loads(ln))
            except ValueError:
                continue
    return rows


def _commit_time(repo: pathlib.Path, rev: str = "HEAD") -> str:
    rc, out = git_run(repo, "log", "-1", "--format=%cI", rev)
    return out.strip() if rc == 0 else ""


def _activity(repo: pathlib.Path) -> dict[str, Any]:
    rc, n = git_run(repo, "rev-list", "--count", "--since=30.days", "HEAD")
    return {"last_commit": _commit_time(repo), "commits_30d": int(n) if rc == 0 and n.strip().isdigit() else 0}


def _item(project: str, r: dict[str, Any]) -> dict[str, Any]:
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
    }


def _now(project: str, track: str, b: dict[str, Any], updated: str) -> dict[str, Any]:
    card = {"p": project, "track": track, "updated": updated}
    for k in BATON_FIELDS:
        v = b.get(k)
        if v:
            card[k] = v
    return card


def harness_project(repo: pathlib.Path) -> dict[str, Any]:
    cfg = json.loads((repo / ".vibe" / "config.json").read_text(encoding="utf-8"))
    name = cfg.get("project_name") or repo.name
    tracks = [str(t["name"]) for t in cfg.get("tracks") or []] or ["main"]
    items = [_item(name, r) for r in _read_jsonl(repo / ".vibe" / "vault.jsonl") if r.get("status") != "done"]
    now = []
    for t in tracks:
        p = repo / ".vibe" / "batons" / f"{t}.json"
        if p.is_file():
            b = json.loads(p.read_text(encoding="utf-8"))
            now.append(_now(name, t, b, b.get("updated_at", "")))
    return {"name": name, "source": "vault", "tracks": tracks, **_activity(repo), "items": items, "now": now}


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
    return {"name": name, "source": source, "tracks": tracks, **_activity(repo), "items": [_item(name, r) for r in rows], "now": now}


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


def snapshot(root: pathlib.Path) -> dict[str, Any]:
    projects, errors = [], []
    for kind, repo in discover(root):
        try:
            projects.append(harness_project(repo) if kind == "vault" else ledger_project(repo, kind))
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
        print(f"{p['name']:<36} {p['source']:<6} items={len(p['items']):>3} now={len(p['now'])} 30d={p['commits_30d']}")
    for e in snap["errors"]:
        print(f"ERROR {e['project']}: {e['error']}")


if __name__ == "__main__":
    main()
