#!/usr/bin/env python3
"""
hooks.py — Unified lifecycle hook adapter for BOTH Claude Code AND Antigravity.

Auto-detects the calling harness from stdin JSON:
  - Claude Code: snake_case (`session_id`, `tool_name`, `stop_hook_active`)
  - Antigravity: camelCase (`conversationId`, `workspacePaths`, `toolCall`, `continuationActive`)

Events:
  python .vibe/hooks.py session-start
  python .vibe/hooks.py compact
  python .vibe/hooks.py rules          (the session rules card, its own hook string)
  python .vibe/hooks.py post-tool
  python .vibe/hooks.py prompt         (the user's message: what they changed on the board since)
  python .vibe/hooks.py stop
"""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import time
from typing import Any

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from core import (  # noqa: E402
    configure_utf8,
    find_project_root,
    git_run,
    is_multi_track,
    load_config,
    local_dir,
    path_owner,
    skip_prefixes,
)
from board_outbox import drain, notice_block, outbox_dir  # noqa: E402
from guards import ANCHORED_PATH_RE, BINARY_SUFFIXES, BOOKKEEPING_NAMES  # noqa: E402

WRAP_SUBJECT_RE = re.compile(r"^Session(?: followup)?(?:\s*\((?P<track>[^)]+)\))?\s*:")


def read_hook_stdin() -> dict[str, Any]:
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return {}
        raw = sys.stdin.read()
        return json.loads(raw) if raw.strip() else {}
    except (OSError, ValueError):
        return {}


def is_antigravity(data: dict[str, Any]) -> bool:
    return any(k in data for k in ("conversationId", "workspacePaths", "hookEventName", "toolCall", "continuationActive"))


def resolve_hook_root(data: dict[str, Any]) -> pathlib.Path:
    ws = data.get("workspacePaths")
    if isinstance(ws, list) and ws and str(ws[0]).strip():
        return find_project_root(str(ws[0]).strip())
    if data.get("cwd"):
        return find_project_root(str(data["cwd"]).strip())
    return find_project_root()


def emit_session_context(text: str, agy: bool) -> None:
    if agy:
        out = {"injectSteps": [{"systemMessage": {"systemMessage": text}}]}
    else:
        out = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}
    sys.stdout.write(json.dumps(out, ensure_ascii=False))


def handle_session_start(data: dict[str, Any], compact: bool = False) -> int:
    agy = is_antigravity(data)
    root = resolve_hook_root(data)
    if not (root / ".vibe" / "config.json").is_file():
        if agy:
            sys.stdout.write("{}")
        return 0
    sid = str(data.get("conversationId") or data.get("session_id") or "").strip()
    cmd_name = "compact" if compact else "start"
    cmd = [sys.executable, str(HERE / "vibe.py"), "--root", str(root), cmd_name]
    if sid:
        cmd.extend(["--session-id", sid])
    try:
        proc = subprocess.run(
            cmd, cwd=str(root), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=45,
        )
        text = (proc.stdout or "").strip()
    except (OSError, subprocess.SubprocessError):
        text = ""
    if text:
        # Guard against Claude Code's 10,000-char per-hook-string truncation ceiling:
        if len(text) > 9200:
            # Claude Code shows only a preview of a hook string over 10,000 chars: point at the whole instead.
            text = text[:9000] + "\n\n_(Cut at 9,000 chars for the hook; nothing is lost on disk. Run `python .vibe/vibe.py load <track>` to read it whole.)_"
        emit_session_context(text, agy=agy)
    elif agy:
        sys.stdout.write("{}")
    return 0


def handle_rules(data: dict[str, Any]) -> int:
    agy = is_antigravity(data)
    root = resolve_hook_root(data)
    card = root / ".vibe" / "RULES.md"
    if (root / ".vibe" / "config.json").is_file() and card.is_file():
        emit_session_context(card.read_text(encoding="utf-8").strip(), agy=agy)
    elif agy:
        sys.stdout.write("{}")
    return 0


def handle_post_tool(data: dict[str, Any]) -> int:
    agy = is_antigravity(data)
    root = resolve_hook_root(data)
    cfg, exists = load_config(root)
    if not exists or not cfg.get("codebase_index", True):
        if agy:
            sys.stdout.write("{}")
        return 0
    index_path = root / "docs" / "CODEBASE_INDEX.md"
    if not index_path.is_file():
        if agy:
            sys.stdout.write("{}")
        return 0

    if agy:
        tc = data.get("toolCall") or {}
        tool = str(tc.get("name") or "").lower()
        targs = tc.get("args") or {}
        fpath = str(targs.get("Path") or "")
        is_write = tool in ("write_file", "edit_file")
        is_shell = tool == "run_command"
    else:
        tool = str(data.get("tool_name") or "")
        targs = data.get("tool_input") or {}
        fpath = str(targs.get("file_path") or "")
        is_write = tool in ("Write", "Edit")
        is_shell = tool in ("Bash", "PowerShell")

    candidates: list[str] = []
    if is_write and fpath:
        try:
            rel = pathlib.Path(fpath).resolve().relative_to(root.resolve()).as_posix()
            candidates.append(rel)
        except (OSError, ValueError):
            pass
    elif is_shell:
        rc, out = git_run(root, "ls-files", "--others", "--exclude-standard", timeout=10)
        if rc == 0:
            candidates.extend(ln.strip().replace("\\", "/") for ln in out.splitlines() if ln.strip())

    if candidates:
        try:
            idx_text = index_path.read_text(encoding="utf-8")
            indexed = {m.strip().replace("\\", "/") for m in ANCHORED_PATH_RE.findall(idx_text)}
        except OSError:
            indexed = set()
        skips = skip_prefixes(cfg)
        extra_sfx = {str(s).lower() for s in (cfg.get("index_skip_suffixes") or [])}
        to_queue: list[str] = []
        for rel in candidates:
            name = pathlib.PurePosixPath(rel).name
            sfx = pathlib.PurePosixPath(rel).suffix.lower()
            if name in BOOKKEEPING_NAMES or sfx in (BINARY_SUFFIXES | extra_sfx):
                continue
            if any(rel == p.rstrip("/") or rel.startswith(p) for p in skips):
                continue
            if rel not in indexed:
                to_queue.append(rel)
        if to_queue:
            qfile = local_dir(root) / "pending-index.txt"
            existing = {ln.strip() for ln in qfile.read_text(encoding="utf-8").splitlines() if ln.strip()} if qfile.is_file() else set()
            fresh = [p for p in to_queue if p not in existing]
            if fresh:
                with open(qfile, "a", encoding="utf-8", newline="\n") as f:
                    f.write("".join(p + "\n" for p in fresh))

    if agy:
        sys.stdout.write("{}")
    return 0


def handle_board(data: dict[str, Any], event: str) -> int:
    """A running session hears what the user changed on the board, without waiting for its next start.

    Runs after a tool call and with each message the user sends. The usual case costs one
    directory listing (nothing waits). When something does wait it is applied here, exactly
    as a start would apply it, and the report is handed to the model. The session's track is
    not known from here, so every track a change concerns also gets it in its inbox.
    """
    if is_antigravity(data):
        return 0  # its hooks take no added context here; its next start applies and reports
    root = resolve_hook_root(data)
    cfg, exists = load_config(root)
    d = outbox_dir(root) if exists else None
    if d is None or not d.is_dir() or not any(d.glob("*.json")):
        return 0
    lines = drain(root, cfg)
    if lines:
        out = {"hookSpecificOutput": {"hookEventName": event, "additionalContext": notice_block(lines)[:9000]}}
        sys.stdout.write(json.dumps(out, ensure_ascii=False))
    return 0


def handle_stop(data: dict[str, Any]) -> int:
    agy = is_antigravity(data)
    if data.get("stop_hook_active") or data.get("continuationActive"):
        if agy:
            sys.stdout.write(json.dumps({"decision": "allow"}))
        return 0

    root = resolve_hook_root(data)
    cfg, exists = load_config(root)
    if not exists:
        if agy:
            sys.stdout.write(json.dumps({"decision": "allow"}))
        return 0

    rc, info = git_run(root, "log", "-1", "--format=%s|%ct")
    if rc != 0 or "|" not in info:
        if agy:
            sys.stdout.write(json.dumps({"decision": "allow"}))
        return 0
    subj, _, ts_str = info.rpartition("|")
    try:
        age = int(time.time()) - int(ts_str)
    except ValueError:
        age = 9999
    m = WRAP_SUBJECT_RE.match(subj)
    if not m or age > 300:
        if agy:
            sys.stdout.write(json.dumps({"decision": "allow"}))
        return 0

    rc_st, status_out = git_run(root, "status", "--porcelain", "-uall")
    if rc_st != 0 or not status_out.strip():
        if agy:
            sys.stdout.write(json.dumps({"decision": "allow"}))
        return 0

    dirty = [ln[3:].split(" -> ")[-1].strip().strip('"').replace("\\", "/") for ln in status_out.splitlines() if len(ln) >= 4]
    my_track = (m.group("track") or "").strip().lower()
    blockers: list[str] = []
    if is_multi_track(cfg) and my_track:
        for p in dirty:
            kind, owner = path_owner(cfg, p)
            if not (kind == "track" and owner != my_track):
                blockers.append(p)
    else:
        blockers = dirty

    if not blockers:
        if agy:
            sys.stdout.write(json.dumps({"decision": "allow"}))
        return 0

    reason = (
        f"Clean-tree check after `{subj}`: uncommitted files remain in your scope ({', '.join(blockers[:10])}). "
        "Commit in-scope changes (`Session followup`) or ask the user whether to stash/discard before stopping."
    )
    if agy:
        sys.stdout.write(json.dumps({"decision": "continue", "reason": reason}))
    else:
        sys.stdout.write(json.dumps({"decision": "block", "reason": reason}))
    return 0


def main() -> None:
    configure_utf8()
    event = (sys.argv[1] if len(sys.argv) > 1 else "").strip().lower()
    data = read_hook_stdin()
    try:
        if event == "session-start":
            sys.exit(handle_session_start(data, compact=False))
        if event == "compact":
            sys.exit(handle_session_start(data, compact=True))
        if event == "rules":
            sys.exit(handle_rules(data))
        if event == "post-tool":
            handle_post_tool(data)
            sys.exit(handle_board(data, "PostToolUse"))
        if event == "prompt":
            sys.exit(handle_board(data, "UserPromptSubmit"))
        if event == "stop":
            sys.exit(handle_stop(data))
    except Exception:  # noqa: BLE001 — hook must never wedge IDE
        if is_antigravity(data):
            sys.stdout.write("{}")
        sys.exit(0)


if __name__ == "__main__":
    main()
