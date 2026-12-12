#!/usr/bin/env python3
"""
Vault & Lessons Queue operations for vibe-harness ("The Filing Cabinet").

Separated from `vibe.py` so Baton lifecycle and Filing-Cabinet CRUD remain cleanly
decoupled and well under the 500-line module target.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
from typing import Any

from core import (
    is_multi_track,
    mint_vault_id,
    read_baton,
    read_jsonl,
    resolve_track,
    today_str,
    track_map,
    track_prefix,
    write_baton,
    write_jsonl,
)


def cmd_defer(root: pathlib.Path, cfg: dict[str, Any], track: str, args: argparse.Namespace) -> int:
    vpath = root / ".vibe" / "vault.jsonl"
    rows = read_jsonl(vpath)
    title = args.title.strip()
    kind = args.kind or ("decide" if title.upper().startswith("DECIDE:") else "task")
    if kind == "decide" and not title.upper().startswith("DECIDE:"):
        title = f"DECIDE: {title}"
    vid = (
        args.id.strip().upper()
        if args.id
        else mint_vault_id(track_prefix(cfg, track), title, {r.get("id", "") for r in rows})
    )
    status = "parked" if args.until else "open"
    item = {
        "id": vid,
        "track": track,
        "kind": kind,
        "status": status,
        "title": title,
        "body": (args.body or "").strip(),
        "until": (args.until or "").strip(),
        "created_at": today_str(),
        "updated_at": today_str(),
    }
    rows.append(item)
    write_jsonl(vpath, rows)
    if args.blocker:
        baton = read_baton(root, track)
        bl = list(baton.get("blockers") or [])
        if vid not in bl:
            bl.append(vid)
            baton["blockers"] = bl
            write_baton(root, track, baton, stamp_head=False)
    print(f"Vaulted `{vid}` ({kind}, {status}) for `{track}`: {title}")
    return 0


def cmd_list(root: pathlib.Path, cfg: dict[str, Any], args: argparse.Namespace) -> int:
    rows = read_jsonl(root / ".vibe" / "vault.jsonl")
    track = (
        resolve_track(cfg, args.track)
        if args.track
        else (None if is_multi_track(cfg) else (resolve_track(cfg, None) or "main"))
    )
    if track and not args.all_tracks:
        rows = [r for r in rows if str(r.get("track", "")).lower() in (track, "all")]
    if args.status != "all":
        rows = [r for r in rows if r.get("status") == args.status]
    if not rows:
        print("Vault: no matching items.")
        return 0
    decides = [r for r in rows if r.get("kind") == "decide" and r.get("status") != "done"]
    others = [r for r in rows if r not in decides]
    if decides:
        print(f"### DECIDE Calls ({len(decides)})")
        for r in decides:
            pk = f" [parked until {r['until']}]" if r.get("status") == "parked" else ""
            print(f"  - `{r['id']}` ({r.get('track')}){pk}: {r.get('title')}")
    if others:
        print(f"### Vault Items ({len(others)})")
        for r in others:
            st = r.get("status", "open")
            extra = (
                f" [until {r['until']}]"
                if st == "parked" and r.get("until")
                else (f" [done: {r.get('resolution', '')}]" if st == "done" else "")
            )
            print(f"  - `{r['id']}` [{st}, {r.get('kind', 'task')}, {r.get('track')}] {r.get('title')}{extra}")
    return 0


def cmd_mutate_vault(root: pathlib.Path, cfg: dict[str, Any], args: argparse.Namespace, op: str) -> int:
    vpath = root / ".vibe" / "vault.jsonl"
    rows = read_jsonl(vpath)
    target_id = args.id.strip().upper()
    matched = next((r for r in rows if str(r.get("id", "")).upper() == target_id), None)
    if not matched:
        sys.stderr.write(f"Vault ID `{target_id}` not found.\n")
        return 1
    matched["updated_at"] = today_str()
    if op == "done":
        matched["status"] = "done"
        matched["resolution"] = (args.reason or "completed").strip()
        t_names = list(track_map(cfg).keys()) if is_multi_track(cfg) else [resolve_track(cfg, None) or "main"]
        for t in t_names:
            b = read_baton(root, t)
            if target_id in {str(x).upper() for x in (b.get("blockers") or [])}:
                b["blockers"] = [x for x in b["blockers"] if str(x).upper() != target_id]
                write_baton(root, t, b, stamp_head=False)
    elif op == "park":
        matched["status"] = "parked"
        matched["until"] = args.until.strip()
    elif op == "unpark":
        matched["status"] = "open"
        matched["until"] = ""
    elif op == "retag":
        new_t = resolve_track(cfg, args.to_track)
        if not new_t:
            sys.stderr.write(f"Unknown track `{args.to_track}`.\n")
            return 1
        matched["track"] = new_t
    write_jsonl(vpath, rows)
    print(f"Updated `{matched['id']}` -> status={matched['status']}, track={matched.get('track')}")
    return 0


def cmd_lesson(root: pathlib.Path, track: str | None, args: argparse.Namespace) -> int:
    lpath = root / ".vibe" / "lessons.jsonl"
    rows = read_jsonl(lpath)
    if getattr(args, "text", None):
        lid = mint_vault_id("KB", args.text, {r.get("id", "") for r in rows})
        rows.append({"id": lid, "track": track or "main", "date": today_str(), "lesson": args.text.strip()})
        write_jsonl(lpath, rows)
        print(f"Queued lesson `{lid}` ({track or 'main'}): {args.text.strip()}")
        return 0
    if getattr(args, "pop", None):
        pop_ids = {x.strip().upper() for x in args.pop.split(",") if x.strip()}
        kept = [r for r in rows if str(r.get("id", "")).upper() not in pop_ids]
        write_jsonl(lpath, kept)
        print(f"Removed {len(rows) - len(kept)} queued lesson(s) from `.vibe/lessons.jsonl`.")
        return 0
    if not rows:
        print("Lessons queue: empty.")
        return 0
    print(f"Queued `*kbdoc` lessons ({len(rows)}):")
    for r in rows:
        print(f"  - `{r['id']}` ({r.get('track')}, {r.get('date')}): {r.get('lesson')}")
    return 0
