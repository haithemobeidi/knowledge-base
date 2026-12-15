#!/usr/bin/env python3
"""
Vault & Lessons Queue operations for vibe-harness ("The Filing Cabinet").

Separated from `vibe.py` so Baton lifecycle and Filing-Cabinet CRUD remain cleanly
decoupled and well under the 500-line module target.

`apply_op` is the ONE place that knows what each verb does to an item. The CLI verbs call it
and write the result; the board's requests (`board_outbox.py`) call the same function, so a
click on the board and a typed command can never mean two different things.
"""

from __future__ import annotations

import argparse
import contextlib
import os
import pathlib
import sys
import time
from typing import Any, Iterator

from core import (
    is_multi_track,
    local_dir,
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

KINDS = ("task", "bug", "idea", "decide")


class VaultError(Exception):
    """A change that cannot be made (unknown ID, unknown track). The message is for the reader."""


@contextlib.contextmanager
def state_lock(root: pathlib.Path, wait: float = 10.0, stale: float = 30.0) -> Iterator[None]:
    """One writer at a time for the Vault and the batons.

    Both are read whole, changed and written whole, so two commands that overlap (two
    sessions, or a session and a start applying the board's requests) would each write back
    what it read and one change would vanish. A lock left by a command that died is taken
    over after `stale` seconds: no honest holder keeps it that long.
    """
    path = local_dir(root) / "state.lock"
    deadline = time.monotonic() + wait
    while True:
        try:
            fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode("ascii"))
            os.close(fd)
            break
        except OSError:  # held (or, on Windows, mid-delete by its last holder)
            with contextlib.suppress(OSError):
                if time.time() - path.stat().st_mtime > stale:
                    path.unlink()
                    continue
            if time.monotonic() > deadline:
                raise TimeoutError(
                    f"`{path}` has been held for over {wait:.0f}s by another vibe command. "
                    "If nothing is running, delete that file and run the command again."
                ) from None
            time.sleep(0.05)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            path.unlink()


class Batons:
    """The tracks' batons: read on first use, changed in memory, written back only if touched."""

    def __init__(self, root: pathlib.Path, cfg: dict[str, Any]) -> None:
        self.root, self.cfg = root, cfg
        self._loaded: dict[str, dict[str, Any]] = {}
        self._touched: set[str] = set()

    def names(self) -> list[str]:
        return list(track_map(self.cfg).keys()) if is_multi_track(self.cfg) else [resolve_track(self.cfg, None) or "main"]

    def get(self, track: str) -> dict[str, Any]:
        t = track.lower()
        if t not in self._loaded:
            self._loaded[t] = read_baton(self.root, t)
        return self._loaded[t]

    def touch(self, track: str) -> None:
        self._touched.add(track.lower())

    def save(self) -> list[str]:
        for t in sorted(self._touched):
            write_baton(self.root, t, self._loaded[t], stamp_head=False)
        return sorted(self._touched)


def item_tracks(row: dict[str, Any]) -> set[str]:
    """An item can be tagged for several tracks (`ios/desktop/android`): it belongs to each."""
    return {t.strip().lower() for t in str(row.get("track") or "").split("/") if t.strip()}


def item_is_for(row: dict[str, Any], track: str | None) -> bool:
    if not track:
        return True
    tags = item_tracks(row)
    return not tags or track.lower() in tags or "all" in tags


def find_row(rows: list[dict[str, Any]], target_id: str) -> dict[str, Any] | None:
    tid = target_id.strip().upper()
    return next((r for r in rows if str(r.get("id", "")).upper() == tid), None)


def vault_count_line(rows: list[dict[str, Any]], track: str | None) -> str:
    """One line, no titles: keeps known problems in sight without loading the Vault."""
    mine = [r for r in rows if item_is_for(r, track)]
    open_rows = [r for r in mine if r.get("status") == "open"]
    parked = sum(1 for r in mine if r.get("status") == "parked")
    parked_calls = sum(1 for r in mine if r.get("status") == "parked" and r.get("kind") == "decide")
    if not open_rows and not parked:
        return ""
    kinds: dict[str, int] = {}
    for r in open_rows:
        k = str(r.get("kind") or "task")
        kinds[k] = kinds.get(k, 0) + 1
    label = {"bug": "bug", "task": "task", "idea": "idea", "decide": "your call"}
    order = ["bug", "decide", "task", "idea"]
    parts = []
    for k in order + sorted(set(kinds) - set(order)):
        n = kinds.get(k, 0)
        if n:
            word = label.get(k, k)
            parts.append(f"{n} {word}{'' if n == 1 else 's'}")
    if parked:
        # A parked call is still the user's to make: say so, without its title.
        calls = f" ({parked_calls} your call{'' if parked_calls == 1 else 's'})" if parked_calls else ""
        parts.append(f"{parked} parked{calls}")
    return ", ".join(parts)


def new_item(
    cfg: dict[str, Any], rows: list[dict[str, Any]], track: str, title: str,
    kind: str | None = None, body: str = "", until: str = "", vid: str = "",
) -> dict[str, Any]:
    """Adds an item to `rows` (in memory) and returns it. A `DECIDE:` title makes it a call."""
    title = title.strip()
    kind = kind or ("decide" if title.upper().startswith("DECIDE:") else "task")
    if kind == "decide" and not title.upper().startswith("DECIDE:"):
        title = f"DECIDE: {title}"
    item = {
        "id": vid.strip().upper() or mint_vault_id(track_prefix(cfg, track), title, {r.get("id", "") for r in rows}),
        "track": track,
        "kind": kind,
        "status": "parked" if until else "open",
        "title": title,
        "body": (body or "").strip(),
        "until": (until or "").strip(),
        "created_at": today_str(),
        "updated_at": today_str(),
    }
    rows.append(item)
    return item


def apply_op(
    cfg: dict[str, Any], rows: list[dict[str, Any]], batons: Batons, op: str, target_id: str, *,
    reason: str = "", until: str = "", kind: str = "", text: str = "", who: str = "", to_track: str = "", track: str = "",
) -> dict[str, Any]:
    """What each verb does to an item. Changes `rows` and `batons` in memory; the caller writes them."""
    row = find_row(rows, target_id)
    if not row:
        raise VaultError(f"Vault ID `{target_id.strip().upper()}` not found.")
    tid = str(row["id"]).upper()
    if op in ("pick", "unpick"):
        # A pick is the track's list of what the founder wants first; the item itself does not change.
        t = resolve_track(cfg, track or None)
        if not t:
            raise VaultError(f"Unknown track `{track}`.")
        b = batons.get(t)
        picks = [str(x) for x in (b.get("picks") or [])]
        has = tid in {x.upper() for x in picks}
        if op == "pick":
            if row.get("status") == "done":
                raise VaultError(f"`{tid}` is already done.")
            if not has:
                b["picks"] = [*picks, str(row["id"])]
                batons.touch(t)
        elif has:
            b["picks"] = [x for x in picks if x.upper() != tid]
            batons.touch(t)
        return row
    if op == "done":
        row["status"] = "done"
        row["resolution"] = (reason or "completed").strip()
        for t in batons.names():  # a closed item leaves every track's blockers and picks
            b = batons.get(t)
            for key in ("blockers", "picks"):
                if tid in {str(x).upper() for x in (b.get(key) or [])}:
                    b[key] = [x for x in b[key] if str(x).upper() != tid]
                    batons.touch(t)
    elif op == "park":
        if not until.strip():
            raise VaultError("Parking needs the event it waits on.")
        row["status"] = "parked"
        row["until"] = until.strip()
    elif op == "unpark":
        row["status"] = "open"
        row["until"] = ""
    elif op == "kind":
        if kind not in KINDS:
            raise VaultError(f"Unknown kind `{kind}`.")
        row["kind"] = kind
    elif op == "note":
        # Progress on an open loop is appended, dated, never rewritten: the item keeps its history.
        row["body"] = (row.get("body") or "").rstrip() + f"\n  → {today_str()}{who}: {text.strip()}"
    elif op == "retag":
        new_t = resolve_track(cfg, to_track)
        if not new_t:
            raise VaultError(f"Unknown track `{to_track}`.")
        row["track"] = new_t
    else:
        raise VaultError(f"Unknown change `{op}`.")
    row["updated_at"] = today_str()
    return row


def cmd_defer(root: pathlib.Path, cfg: dict[str, Any], track: str, args: argparse.Namespace) -> int:
    vpath = root / ".vibe" / "vault.jsonl"
    with state_lock(root):
        rows = read_jsonl(vpath)
        item = new_item(cfg, rows, track, args.title, args.kind, args.body, args.until, args.id)
        write_jsonl(vpath, rows)
        if args.blocker:
            baton = read_baton(root, track)
            bl = list(baton.get("blockers") or [])
            if item["id"] not in bl:
                bl.append(item["id"])
                baton["blockers"] = bl
                write_baton(root, track, baton, stamp_head=False)
    print(f"Vaulted `{item['id']}` ({item['kind']}, {item['status']}) for `{track}`: {item['title']}")
    return 0


def cmd_list(root: pathlib.Path, cfg: dict[str, Any], args: argparse.Namespace) -> int:
    rows = read_jsonl(root / ".vibe" / "vault.jsonl")
    track = (
        resolve_track(cfg, args.track)
        if args.track
        else (None if is_multi_track(cfg) else (resolve_track(cfg, None) or "main"))
    )
    if track and not args.all_tracks:
        rows = [r for r in rows if item_is_for(r, track)]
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


def cmd_show(root: pathlib.Path, args: argparse.Namespace) -> int:
    """Prints items whole: the Vault keeps every word, so this is how a session reads one."""
    rows = read_jsonl(root / ".vibe" / "vault.jsonl")
    wanted = [x.strip().upper() for x in args.ids if x.strip()]
    missing = 0
    for vid in wanted:
        r = find_row(rows, vid)
        if not r:
            sys.stderr.write(f"Vault ID `{vid}` not found.\n")
            missing += 1
            continue
        until = f" until {r['until']}" if r.get("until") else ""
        print(f"## `{r['id']}` [{r.get('status', 'open')}{until}, {r.get('kind', 'task')}, {r.get('track')}] {r.get('title', '')}")
        if r.get("resolution"):
            print(f"Resolution: {r['resolution']}")
        print((r.get("body") or "").rstrip() or "(no body)")
        print()
    return 1 if missing else 0


def cmd_mutate_vault(root: pathlib.Path, cfg: dict[str, Any], args: argparse.Namespace, op: str) -> int:
    vpath = root / ".vibe" / "vault.jsonl"
    track = getattr(args, "track", None) or ""
    with state_lock(root):
        rows = read_jsonl(vpath)
        batons = Batons(root, cfg)
        try:
            row = apply_op(
                cfg, rows, batons, op, args.id,
                reason=getattr(args, "reason", "") or "",
                until=getattr(args, "until", "") or "",
                kind=getattr(args, "kind", "") or "",
                text=getattr(args, "text", "") or "",
                who=f" ({track})" if (op == "note" and track) else "",
                to_track=getattr(args, "to_track", "") or "",
                track=track,
            )
        except VaultError as exc:
            sys.stderr.write(f"{exc}\n")
            return 1
        if op not in ("pick", "unpick"):
            write_jsonl(vpath, rows)
        batons.save()
    if op == "pick":
        print(f"Picked `{row['id']}` for `{resolve_track(cfg, track or None)}`: shown first at that track's next start, until it is done or unpicked.")
    elif op == "unpick":
        print(f"Unpicked `{row['id']}` for `{resolve_track(cfg, track or None)}`.")
    else:
        print(f"Updated `{row['id']}` -> status={row['status']}, track={row.get('track')}")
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
