#!/usr/bin/env python3
"""
board_outbox.py: what the user changed on the board, waiting for a session to apply it.

The board never writes into a project's tracked files. Each click becomes one small request
file under `.vibe/.local/board-outbox/` (ignored by git). The next `vibe start`, `load`, `end`
or `board` in the project applies the waiting requests through the same code as the typed
verbs (`vault_ops.apply_op`), reports each one, and the change rides that session's own
commit. Until then the request can be taken back without a trace.

One request is one file, so adding, applying and taking back never rewrite a shared file,
and a request is claimed by renaming it: two starts at the same moment cannot both apply it.

Sessions react at three moments: a start (`applied_block` leads the brief), the user's next
message or a running session's next tool call (`hooks.py` calls `drain` and injects the same
report), and, for the tracks a change concerns but that did not apply it, their next start
(the change is left in their baton inbox until they acknowledge it).
"""

from __future__ import annotations

import contextlib
import copy
import json
import os
import pathlib
import re
import secrets
import threading
import time
from typing import Any

from core import append_jsonl, is_multi_track, local_dir, now_iso, read_jsonl, resolve_track, today_str, write_jsonl
from vault_ops import KINDS, Batons, VaultError, apply_op, find_row, item_tracks, new_item, state_lock

OPS = ("done", "pick", "unpick", "kind", "park", "unpark", "retag", "note", "answer", "new")
RID_RE = re.compile(r"^\d{13}-[0-9a-f]{8}$")
ID_RE = re.compile(r"^[A-Za-z]{1,8}-[A-Za-z0-9]{1,12}$")
WHO = " (user, board)"
USER_LINE_RE = re.compile(r"^\s*(?:→|->)\s*(\d{4}-\d{2}-\d{2}) \(user, board\):\s*(.*)$")
RESOLUTIONS = {"fixed": "fixed (marked on the board)", "wontdo": "won't do (closed on the board)"}
KIND_WORDS = {"task": "a task", "bug": "a bug", "idea": "an idea", "decide": "your call"}
ORPHAN_SECONDS = 120
PARK_DEFAULT = "the user brings it back"
INBOX_OPS = ("done", "park", "unpark", "retag", "note", "new")  # picks and answers reach a track through its pick list
INBOX_FROM = "the user (board)"
THREAD_WARNING = " ⚠ Your current thread names this item: reconcile its next step with this change."
_RID_LOCK = threading.Lock()  # the helper serves requests on several threads
_last_rid_ms = 0


def outbox_dir(root: pathlib.Path) -> pathlib.Path:
    # Named, never created here: the board's read-only snapshot calls this in every project.
    return root / ".vibe" / ".local" / "board-outbox"


def _line(value: Any, cap: int) -> str:
    """One line of text: whitespace runs (newlines too) become one space."""
    return re.sub(r"\s+", " ", str(value or "")).strip()[:cap]


def _block(value: Any, cap: int) -> str:
    """Several lines of text, with nothing a terminal or a diff would choke on."""
    s = str(value or "").replace("\r\n", "\n").replace("\r", "\n")
    return "".join(ch for ch in s if ch in "\n\t" or ord(ch) >= 32).strip()[:cap]


def clean(cfg: dict[str, Any], raw: Any) -> dict[str, Any]:
    """A request reduced to the fields its change takes, each checked. Raises VaultError.

    Run when the board hands a request over AND again when a session applies it: the file
    sat on disk in between, and nothing read from disk is trusted to be well formed.
    """
    if not isinstance(raw, dict):
        raise VaultError("Not a request.")
    op = str(raw.get("op") or "")
    if op not in OPS:
        raise VaultError(f"Unknown change `{op}`.")
    req: dict[str, Any] = {"op": op}

    def track_of(key: str) -> str:
        if not is_multi_track(cfg):
            return resolve_track(cfg, None) or "main"
        val = str(raw.get(key) or "").strip()
        t = resolve_track(cfg, val) if val else None
        if not t:
            raise VaultError(f"Unknown track `{val}`." if val else "That change needs a track.")
        return t

    if op != "new":
        vid = str(raw.get("id") or "").strip().upper()
        if not ID_RE.match(vid):
            raise VaultError("That item has no usable ID.")
        req["id"] = vid
    if op in ("pick", "unpick"):
        req["track"] = track_of("track")
    elif op == "done":
        req["reason"] = str(raw.get("reason") or "fixed")
        if req["reason"] not in RESOLUTIONS:
            raise VaultError(f"Unknown way to close `{req['reason']}`.")
    elif op == "kind":
        req["kind"] = str(raw.get("kind") or "")
        if req["kind"] not in KINDS:
            raise VaultError(f"Unknown kind `{req['kind']}`.")
    elif op == "park":
        req["until"] = _line(raw.get("until"), 300) or PARK_DEFAULT  # "not now", with no event named
    elif op == "retag":
        req["to_track"] = track_of("to_track")
    elif op in ("note", "answer"):
        req["text"] = _block(raw.get("text"), 4000)
        if not req["text"]:
            raise VaultError("Nothing was written.")
    elif op == "new":
        req["title"] = _line(raw.get("title"), 300)
        if not req["title"]:
            raise VaultError("A new item needs a title.")
        req["kind"] = str(raw.get("kind") or "task")
        if req["kind"] not in KINDS:
            raise VaultError(f"Unknown kind `{req['kind']}`.")
        req["track"] = track_of("track")
        req["body"] = _block(raw.get("body"), 8000)
        req["pick"] = bool(raw.get("pick"))
    for meta in ("rid", "at"):
        if isinstance(raw.get(meta), str):
            req[meta] = raw[meta][:40]
    return req


def describe(req: dict[str, Any], row: dict[str, Any] | None = None) -> str:
    """One plain line saying what a (cleaned) request does, for the start report and the board."""
    op, vid = req["op"], f"`{(row or {}).get('id') or req.get('id', '')}`"
    short = lambda s: s if len(s) <= 90 else s[:89].rstrip() + "…"  # noqa: E731
    if op == "done":
        return f"{vid} marked fixed" if req["reason"] == "fixed" else f"{vid} closed, won't do"
    if op == "pick":
        return f"{vid} picked for `{req['track']}`"
    if op == "unpick":
        return f"{vid} unpicked for `{req['track']}`"
    if op == "kind":
        return f"{vid} is now {KIND_WORDS[req['kind']]}"
    if op == "park":
        return f"{vid} parked until {short(req['until'])}"
    if op == "unpark":
        return f"{vid} reopened"
    if op == "retag":
        return f"{vid} moved to `{req['to_track']}`"
    if op == "note":
        return f"note on {vid}: “{short(_line(req['text'], 400))}”"
    if op == "answer":
        return f"{vid} answered: “{short(_line(req['text'], 400))}”"
    picked = ", picked" if req.get("pick") else ""
    return f"new {req['kind'] if req['kind'] != 'decide' else 'call'} for `{req['track']}`{picked}: {short(req['title'])}" + (
        f" ({vid})" if row and not row.get("_new") else ""
    )


def _next_rid(d: pathlib.Path) -> str:
    """A request's name, later than every request already issued or waiting, so the outbox's name order
    is the order the changes were made in. A bare millisecond is not: two clicks in one millisecond were
    then ordered by their random suffix (seen on a Mac, 2026-12-15)."""
    global _last_rid_ms
    waiting = [int(f.name[:13]) for f in d.glob("*.json") if RID_RE.match(f.stem)]
    _last_rid_ms = max(int(time.time() * 1000), _last_rid_ms + 1, max(waiting, default=0) + 1)
    return f"{_last_rid_ms:013d}-{secrets.token_hex(4)}"


def write_request(root: pathlib.Path, cfg: dict[str, Any], raw: Any) -> dict[str, Any]:
    """Checks a request and puts it in the outbox. Returns it with its `rid`."""
    req = clean(cfg, raw)
    d = outbox_dir(root)
    d.mkdir(parents=True, exist_ok=True)
    with _RID_LOCK:
        req["rid"] = _next_rid(d)
    req["at"] = now_iso()
    tmp = d / f".{req['rid']}.tmp"
    tmp.write_text(json.dumps(req, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, d / f"{req['rid']}.json")  # appears whole or not at all
    return req


def pending(root: pathlib.Path) -> list[dict[str, Any]]:
    """The waiting requests, oldest first."""
    d = outbox_dir(root)
    out: list[dict[str, Any]] = []
    for f in sorted(d.glob("*.json")) if d.is_dir() else []:
        with contextlib.suppress(OSError, ValueError):
            req = json.loads(f.read_text(encoding="utf-8"))
            if isinstance(req, dict):
                req["rid"] = f.stem
                out.append(req)
    return out


def cancel(root: pathlib.Path, rid: str) -> bool:
    """Takes a waiting request back. False if a session has already applied (or claimed) it."""
    if not RID_RE.match(rid or ""):
        return False
    try:
        (outbox_dir(root) / f"{rid}.json").unlink()
        return True
    except OSError:
        return False


def apply_request(cfg: dict[str, Any], rows: list[dict[str, Any]], batons: Batons, raw: Any, preview: bool = False) -> dict[str, Any]:
    """Applies one request in memory and returns the item it touched. Raises VaultError to skip it."""
    req = clean(cfg, raw)
    op = req["op"]
    if op == "new":
        vid = f"NEW-{str(req.get('rid') or secrets.token_hex(4))[-8:]}".upper() if preview else ""
        row = new_item(cfg, rows, req["track"], req["title"], req["kind"], req["body"], vid=vid)
        if preview:
            row["_new"] = True
        if req["pick"]:
            apply_op(cfg, rows, batons, "pick", row["id"], track=req["track"])
        return row
    row = find_row(rows, req["id"])
    if not row:
        raise VaultError(f"`{req['id']}` is no longer in the Vault.")
    if row.get("status") == "done" and op not in ("unpark", "note", "unpick"):
        raise VaultError(f"`{req['id']}` was already done.")
    if op == "done":
        return apply_op(cfg, rows, batons, "done", req["id"], reason=f"{RESOLUTIONS[req['reason']]}, {today_str()}")
    if op == "note":
        return apply_op(cfg, rows, batons, "note", req["id"], text=req["text"], who=WHO)
    if op == "answer":
        # The ruling goes on the item, and the item goes first for the track that waited on it.
        apply_op(cfg, rows, batons, "note", req["id"], text="RULING: " + req["text"], who=WHO)
        names = batons.names()
        for t in [t for t in names if t in item_tracks(row)] or ([] if is_multi_track(cfg) else names):
            apply_op(cfg, rows, batons, "pick", req["id"], track=t)
        return row
    return apply_op(
        cfg, rows, batons, op, req["id"],
        until=req.get("until", ""), kind=req.get("kind", ""), to_track=req.get("to_track", ""), track=req.get("track", ""),
    )


def _tell_tracks(batons: Batons, req: dict[str, Any], row: dict[str, Any], before: set[str], text: str, own_track: str | None) -> str:
    """Leaves a change in the inbox of every track it concerns except the one applying it.

    Returns a warning for the applying session when ITS OWN thread names the item (the user
    closed or parked the very thing the baton says to do next).
    """
    names, vid = batons.names(), str(row.get("id", ""))

    def thread_names_item(t: str) -> bool:
        b = batons.get(t)
        return bool(vid) and bool(re.search(rf"(?<![\w-]){re.escape(vid)}(?![\w-])", f"{b.get('active_goal', '')} {b.get('next_step', '')}", re.I))

    warn = THREAD_WARNING if own_track in names and thread_names_item(str(own_track)) else ""
    if req["op"] not in INBOX_OPS or (req["op"] == "new" and req.get("pick")):
        return warn
    tags = item_tracks(row) | before
    for t in names if (not tags or "all" in tags) else [t for t in names if t in tags]:
        if t == own_track:
            continue
        b = batons.get(t)
        message = text + (THREAD_WARNING if thread_names_item(t) else "")
        b["pings"] = [*list(b.get("pings") or []), {"from": INBOX_FROM, "date": today_str(), "message": message}]
        batons.touch(t)
    return warn


def drain(root: pathlib.Path, cfg: dict[str, Any], own_track: str | None = None) -> list[str]:
    """Applies every waiting request and returns one report line each (empty: nothing waited).

    `own_track`: the track of the session applying them, when known. It reads the report, so
    it gets no inbox copy; every other track a change concerns does.
    """
    d = outbox_dir(root)
    if not d.is_dir():
        return []
    for f in d.glob("*.claimed"):  # a claim left by a command that died goes back in the queue
        with contextlib.suppress(OSError):
            if time.time() - f.stat().st_mtime > ORPHAN_SECONDS:
                f.rename(f.with_suffix(".json"))
    claimed: list[pathlib.Path] = []
    for f in sorted(d.glob("*.json")):
        with contextlib.suppress(OSError):  # lost the race for this one: another start has it
            target = f.with_suffix(".claimed")
            f.rename(target)
            os.utime(target)
            claimed.append(target)
    if not claimed:
        return []
    vpath = root / ".vibe" / "vault.jsonl"
    lines: list[str] = []
    log: list[dict[str, Any]] = []
    try:
        with state_lock(root):
            rows = read_jsonl(vpath)
            batons = Batons(root, cfg)
            for f in claimed:
                raw: Any = None
                with contextlib.suppress(OSError, ValueError):
                    raw = json.loads(f.read_text(encoding="utf-8"))
                entry = {"rid": f.stem, "applied_at": now_iso(), "op": (raw or {}).get("op", "?") if isinstance(raw, dict) else "?"}
                try:
                    old = find_row(rows, str(raw.get("id", ""))) if isinstance(raw, dict) else None
                    before = item_tracks(old) if old else set()
                    row = apply_request(cfg, rows, batons, raw)
                    req = clean(cfg, raw)
                    text = describe(req, row)
                    lines.append(f"  - {text}{_tell_tracks(batons, req, row, before, text, own_track)}")
                    entry.update(outcome="applied", text=text, id=row.get("id", ""))
                except VaultError as exc:
                    what = (raw or {}).get("id") or (raw or {}).get("title") or "a request" if isinstance(raw, dict) else "a request"
                    lines.append(f"  - NOT applied ({entry['op']} {what}): {exc}")
                    entry.update(outcome="skipped", text=f"{entry['op']} {what}: {exc}", id=str((raw or {}).get("id", "")) if isinstance(raw, dict) else "")
                log.append(entry)
            write_jsonl(vpath, rows)
            batons.save()
    except TimeoutError as exc:
        for f in claimed:  # nothing was written: hand them back for the next start
            with contextlib.suppress(OSError):
                f.rename(f.with_suffix(".json"))
        return [f"  - (the board's {len(claimed)} waiting change(s) were not applied this time: {exc})"]
    for entry in log:
        append_jsonl(local_dir(root) / "board-applied.jsonl", entry)
    for f in claimed:
        with contextlib.suppress(OSError):
            f.unlink()
    return lines


def applied_block(lines: list[str]) -> list[str]:
    """The start's report of what the board asked for, with whose commit carries it."""
    if not lines:
        return []
    return [
        f"📥 **APPLIED FROM THE BOARD ({len(lines)}):** the user's own changes, made on the board and now in the Vault. "
        "They are this session's to commit with its work; say them in your read-back.",
        *lines,
        "",
    ]


def notice_block(lines: list[str]) -> str:
    """What a RUNNING session is told when the user changes the board under it."""
    return "\n".join([
        f"📥 **THE USER JUST CHANGED THIS ON THE BOARD ({len(lines)}):** applied to the Vault now, and this session's to commit with its work.",
        *lines,
        "If one of them touches what you are doing (an item closed, parked, moved, or a new instruction on it), stop and adjust "
        "before your next step, and tell the user what you changed. One item whole: `python .vibe/vibe.py show <ID>`. "
        "The same lines sit in the track inboxes until acknowledged: `python .vibe/vibe.py save --ack-pings` once handled.",
    ])


def picked_block(track: str, baton: dict[str, Any], vault: list[dict[str, Any]]) -> list[str]:
    """What the user picked for this track, with the last thing they wrote on each."""
    live = [r for r in (find_row(vault, str(x)) for x in (baton.get("picks") or [])) if r and r.get("status") != "done"]
    if not live:
        return []
    out = [
        f"⭐ **PICKED BY THE USER FOR `{track}` ({len(live)}):** these come first, before the next step below, "
        "unless the user says otherwise. Name them in your read-back."
    ]
    for r in live:
        word = {"decide": "your call", "bug": "bug", "idea": "idea"}.get(str(r.get("kind")), "task")
        parked = ", parked" if r.get("status") == "parked" else ""
        out.append(f"  - `{r['id']}` ({word}{parked}): {r.get('title', '')}")
        said = [m for m in (USER_LINE_RE.match(ln) for ln in str(r.get("body") or "").splitlines()) if m]
        if said:
            text = said[-1].group(2)
            out.append(f"    ↳ user, {said[-1].group(1)}: {text if len(text) <= 400 else text[:399].rstrip() + '…'}")
    out.append("_(One item whole: `python .vibe/vibe.py show <ID>`. A pick stays until the item is done or `vibe unpick <ID>`.)_\n")
    return out


def preview(root: pathlib.Path, cfg: dict[str, Any], rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], Batons, list[dict[str, Any]]]:
    """For the board: the Vault and the batons as they will be once the waiting requests apply.

    Nothing is written. Each touched row carries `_waiting` (the request ids), so the board
    shows a change as waiting for exactly as long as its request file exists.
    """
    rows = copy.deepcopy(rows)
    batons = Batons(root, cfg)
    waiting: list[dict[str, Any]] = []
    for raw in pending(root):
        entry = {"rid": raw.get("rid", ""), "at": raw.get("at", ""), "op": str(raw.get("op", "")), "id": str(raw.get("id", "")), "ok": True}
        try:
            row = apply_request(cfg, rows, batons, raw, preview=True)
            entry["text"] = describe(clean(cfg, raw), row)
            entry["id"] = str(row.get("id", ""))
            row.setdefault("_waiting", []).append(entry["rid"])
        except VaultError as exc:
            entry.update(ok=False, text=f"will not apply: {exc}")
        waiting.append(entry)
    return rows, batons, waiting


def recent_skips(root: pathlib.Path, days: int = 7) -> list[dict[str, Any]]:
    """Requests a session could not apply lately: the board says so instead of losing them silently."""
    cutoff = time.time() - days * 86400
    out = []
    for r in read_jsonl(root / ".vibe" / ".local" / "board-applied.jsonl"):
        try:
            rid_ms = int(str(r.get("rid", ""))[:13])
        except ValueError:
            continue
        if r.get("outcome") == "skipped" and rid_ms / 1000 >= cutoff:
            out.append({"rid": r.get("rid", ""), "text": r.get("text", ""), "applied_at": r.get("applied_at", "")})
    return out
