#!/usr/bin/env python3
"""
vibe.py — Unified CLI for vibe-harness ("Baton + Vault").
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from board_outbox import applied_block, drain, pending  # noqa: E402
from brief import partition_dirty, render_baton_brief, sync_line  # noqa: E402
from core import (  # noqa: E402
    append_jsonl,
    baton_path,
    check_branch_guard,
    check_remote_sync,
    configure_utf8,
    default_baton,
    find_project_root,
    head_sha,
    is_multi_track,
    load_config,
    now_iso,
    read_active_session,
    read_baton,
    read_jsonl,
    record_active_session,
    resolve_track,
    today_str,
    track_map,
    unwrapped_commits,
    write_baton,
    write_jsonl,
)
from guards import (  # noqa: E402
    check_codebase_index,
    check_file_caps,
    run_check_commands,
    scan_secrets,
)
from vault_ops import cmd_defer, cmd_lesson, cmd_list, cmd_mutate_vault, cmd_show  # noqa: E402


def _require_track(root: pathlib.Path, cfg: dict[str, Any], raw: str | None, session_id: str = "") -> str:
    if not is_multi_track(cfg):
        return resolve_track(cfg, raw) or "main"
    if raw:
        t = resolve_track(cfg, raw)
        if not t:
            sys.stderr.write(f"Unknown track `{raw}`. Declared tracks: {', '.join(track_map(cfg).keys())}\n")
            sys.exit(1)
        return t
    sess = read_active_session(root, session_id=session_id)
    if sess.get("track") and resolve_track(cfg, sess["track"]):
        return str(sess["track"]).lower()
    sys.stderr.write(f"Multi-track repo requires `--track <name>` ({', '.join(track_map(cfg).keys())}).\n")
    sys.exit(1)


def cmd_init(root: pathlib.Path, args: argparse.Namespace) -> int:
    vibe_dir = root / ".vibe"
    (vibe_dir / "batons").mkdir(parents=True, exist_ok=True)
    (vibe_dir / ".gitignore").write_text(".local/\n__pycache__/\n", encoding="utf-8", newline="\n")
    cfg_path = vibe_dir / "config.json"
    cfg, exists = load_config(root)
    if args.name:
        cfg["project_name"] = args.name
    if args.check_cmd is not None:
        cfg["check_command"] = args.check_cmd
    if args.tracks:
        tracks = []
        for spec in args.tracks.split(","):
            parts = [p.strip() for p in spec.strip().split(":")]
            if parts and parts[0]:
                name = parts[0].lower()
                prefix = parts[1].upper() if len(parts) > 1 and parts[1] else name[:1].upper()
                owns = [o for o in parts[2].split(";") if o] if len(parts) > 2 else []
                tracks.append({"name": name, "prefix": prefix, "owns": owns, "aliases": []})
        cfg["tracks"] = tracks
    if not exists or args.name or args.tracks or args.check_cmd is not None:
        cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    target_tracks = [t["name"] for t in (cfg.get("tracks") or [])] or ["main"]
    for t in target_tracks:
        if not baton_path(root, t).is_file():
            write_baton(root, t, default_baton(t))
    print(f"Initialized .vibe/ in {root} (tracks: {', '.join(target_tracks)})")
    return 0


def cmd_start(root: pathlib.Path, cfg: dict[str, Any], args: argparse.Namespace) -> int:
    guard_err = check_branch_guard(root, cfg)
    if guard_err:
        print(f"🚨 **BRANCH/WORKTREE GUARD TRIPPED:** {guard_err}\nStop immediately and report to user.")
        return 1
    sync = check_remote_sync(root, do_fetch=not args.no_fetch)
    s_text, block_msg = sync_line(root, sync, auto_pull=not args.no_fetch)
    if block_msg:
        print(block_msg)
        return 1
    if not is_multi_track(cfg):
        track = resolve_track(cfg, None) or "main"
        applied, dirty = _apply_board(root, cfg, track, sync["dirty"])
        record_active_session(root, track, session_id=args.session_id or "")
        sys.stdout.write(render_baton_brief(root, cfg, track, s_text, dirty, applied=applied))
        return 0

    proj_title = cfg.get("project_name") or root.name
    lines = [f"## Vibe Session Start — `{proj_title}` (Multi-Track)", f"- **Sync:** {s_text}", "- **Tracks:**"]
    for name in track_map(cfg):
        b = read_baton(root, name)
        uw = unwrapped_commits(root, cfg, name, b)
        pings = b.get("pings") or []
        picks = b.get("picks") or []
        flags = (
            ([f"⚠️ {len(uw)} unwrapped commit(s)"] if uw else [])
            + ([f"⭐ {len(picks)} picked by the user"] if picks else [])
            + ([f"📬 {len(pings)} ping(s)"] if pings else [])
        )
        flag_str = f"  _[{', '.join(flags)}]_" if flags else ""
        lines.append(f"  - `{name}`: {b.get('active_goal') or '(idle)'}{flag_str}")
    waiting = len(pending(root))
    if waiting:
        lines.append(f"- **Board:** {waiting} change(s) the user made on the board are waiting; the track's load applies them.")
    lines.append(
        "\n**Start Action:** Take the track from the user's message (or ask which track), then run:\n"
        "`python .vibe/vibe.py load <track>`"
    )
    print("\n".join(lines))
    return 0


def cmd_load(root: pathlib.Path, cfg: dict[str, Any], args: argparse.Namespace) -> int:
    guard_err = check_branch_guard(root, cfg)
    if guard_err:
        print(f"🚨 **BRANCH/WORKTREE GUARD TRIPPED:** {guard_err}")
        return 1
    track = _require_track(root, cfg, args.track, session_id=args.session_id or "")
    sync = check_remote_sync(root, do_fetch=args.fetch)
    s_text, block_msg = sync_line(root, sync, auto_pull=args.fetch)
    if block_msg:
        print(block_msg)
        return 1
    applied, dirty = _apply_board(root, cfg, track, sync["dirty"])
    record_active_session(root, track, session_id=args.session_id or "")
    sys.stdout.write(render_baton_brief(root, cfg, track, s_text, dirty, compact=args.compact, applied=applied))
    return 0


def _apply_board(root: pathlib.Path, cfg: dict[str, Any], track: str, dirty: list[str]) -> tuple[list[str], list[str]]:
    """Applies what the user changed on the board, after the sync so a pull is never blocked by it."""
    applied = drain(root, cfg, own_track=track)
    if applied:  # the Vault (and maybe a baton) just changed: show the tree as it is now
        dirty = check_remote_sync(root, do_fetch=False)["dirty"]
    return applied, dirty


def cmd_board(root: pathlib.Path, cfg: dict[str, Any], args: argparse.Namespace) -> int:
    """Mid-session: apply what the user changed on the board since the start, and say what it was."""
    track = resolve_track(cfg, args.track) if args.track else (read_active_session(root).get("track") if is_multi_track(cfg) else resolve_track(cfg, None))
    applied = drain(root, cfg, own_track=track or None)
    print("\n".join(applied_block(applied)) if applied else "Board: nothing waiting.")
    return 0


def cmd_save(root: pathlib.Path, cfg: dict[str, Any], args: argparse.Namespace) -> int:
    track = _require_track(root, cfg, args.track)
    baton = read_baton(root, track)
    if args.goal is not None:
        baton["active_goal"] = args.goal.strip()
    if args.did is not None:
        baton["last_did"] = args.did.strip()
    if args.next_step is not None:
        baton["next_step"] = args.next_step.strip()
    if args.if_fails is not None:
        baton["if_fails"] = args.if_fails.strip()
    if args.status is not None:
        baton["status"] = args.status.strip()
    if args.confirm is not None:
        baton["confirm"] = args.confirm.strip()
    if args.doc is not None:
        baton["thread_doc"] = args.doc.strip().replace("\\", "/")
    if args.clear_context:
        baton["ephemeral_context"] = []
    if args.context:
        baton["ephemeral_context"] = [c.strip() for c in args.context if c.strip()]
    if args.add_context:
        existing = list(baton.get("ephemeral_context") or [])
        for c in args.add_context:
            if c.strip() and c.strip() not in existing:
                existing.append(c.strip())
        baton["ephemeral_context"] = existing
    if args.files is not None:
        baton["active_files"] = [f.strip() for chunk in args.files for f in chunk.split(",") if f.strip()]
    if args.add_blocker:
        bl = list(baton.get("blockers") or [])
        for bid in args.add_blocker:
            if bid.upper() not in {x.upper() for x in bl}:
                bl.append(bid.upper())
        baton["blockers"] = bl
    if args.remove_blocker:
        rem = {b.upper() for b in args.remove_blocker}
        baton["blockers"] = [x for x in (baton.get("blockers") or []) if x.upper() not in rem]
    if args.ack_pings:
        baton["pings"] = []
    write_baton(root, track, baton, stamp_head=True)
    print(f"Saved Baton `.vibe/batons/{track}.json` @ {head_sha(root, short=True) or 'uncommitted'}")
    return 0


def cmd_ping(root: pathlib.Path, cfg: dict[str, Any], args: argparse.Namespace) -> int:
    target = resolve_track(cfg, args.to_track)
    if not target:
        sys.stderr.write(f"Unknown target track `{args.to_track}`.\n")
        return 1
    sender = resolve_track(cfg, args.from_track) if args.from_track else (read_active_session(root).get("track") or "peer")
    baton = read_baton(root, target)
    baton["pings"] = [*list(baton.get("pings") or []), {"from": sender, "date": today_str(), "message": args.message.strip()}]
    write_baton(root, target, baton, stamp_head=False)
    print(f"Queued ping for `{target}` from `{sender}` in `.vibe/batons/{target}.json`")
    return 0


def cmd_finish(root: pathlib.Path, cfg: dict[str, Any], args: argparse.Namespace) -> int:
    track = _require_track(root, cfg, args.track)
    baton = read_baton(root, track)
    old_goal = baton.get("active_goal") or "(unnamed thread)"
    append_jsonl(
        root / ".vibe" / "history.jsonl",
        {"event": "finish", "track": track, "goal": old_goal, "summary": args.summary.strip(), "commit": head_sha(root, short=True), "at": now_iso()},
    )
    baton.update({"active_goal": "", "ephemeral_context": [], "thread_doc": "", "last_did": f"Finished `{old_goal}`: {args.summary.strip()}", "next_step": "", "if_fails": "", "active_files": [], "blockers": []})
    if args.activate:
        vpath = root / ".vibe" / "vault.jsonl"
        rows = read_jsonl(vpath)
        aid = args.activate.strip().upper()
        for r in rows:
            if str(r.get("id", "")).upper() == aid:
                baton["active_goal"] = r.get("title", "")
                baton["next_step"] = r.get("body") or r.get("title", "")
                r["status"] = "done"
                r["resolution"] = "promoted to active Baton"
                write_jsonl(vpath, rows)
                break
    write_baton(root, track, baton, stamp_head=True)
    print(f"Completed thread `{old_goal}` on `{track}` (ephemeral context cleared — graduate durable rules to AGENTS.md / DECISIONS.md).")
    if not baton["active_goal"]:
        print("\nOpen Vault items for next thread selection:")
        cmd_list(root, cfg, argparse.Namespace(track=track, status="open", all_tracks=False))
    return 0


def cmd_end(root: pathlib.Path, cfg: dict[str, Any], args: argparse.Namespace) -> int:
    guard_err = check_branch_guard(root, cfg)
    if guard_err:
        print(f"🚨 {guard_err}")
        return 1
    track = _require_track(root, cfg, args.track)
    since = read_active_session(root, track=track).get("started_commit") or ""
    applied = drain(root, cfg, own_track=track)  # before the wrap's commit, so it carries them
    if applied:
        print("\n".join(applied_block(applied)))

    baton = read_baton(root, track)
    if args.did is not None:
        baton["last_did"] = args.did.strip()
    if args.next_step is not None:
        baton["next_step"] = args.next_step.strip()
    if args.if_fails is not None:
        baton["if_fails"] = args.if_fails.strip()
    if args.status is not None:
        baton["status"] = args.status.strip()
    if args.confirm is not None:
        baton["confirm"] = args.confirm.strip()
    if args.doc is not None:
        baton["thread_doc"] = args.doc.strip().replace("\\", "/")
    if baton.get("active_goal"):
        # The handover's two most-often-missing parts are required, not optional.
        missing = [flag for flag, key in (("--next", "next_step"), ("--if-fails", "if_fails"), ("--confirm", "confirm")) if not baton.get(key)]
        if missing:
            print(
                f"STOP: the Baton has no {', '.join('`' + m + '`' for m in missing)}. Pass them so the next session knows its "
                "exact move, what to do if it fails, and the one thing to restate before starting."
            )
            return 1

    failures: list[str] = []
    notes: list[str] = []
    if not args.skip_check:
        ok_chk, chk_lines = run_check_commands(root, cfg, track=track, since=since, reuse_receipt=True)
        (notes if ok_chk else failures).extend(chk_lines)
    if cfg.get("secret_scan", True):
        ok_sec, sec_lines = scan_secrets(root)
        (notes if ok_sec else failures).extend(sec_lines)
    caps_res = check_file_caps(root, cfg, track=track, since=since)
    (notes if caps_res["ok"] else failures).extend(caps_res["lines"])
    ok_idx, idx_lines = check_codebase_index(root, cfg, track=track, since=since)
    (notes if ok_idx else failures).extend(idx_lines)

    if failures:
        print("🚨 `/end` STOPPED BY SAFETY GUARDS:")
        for ln in failures:
            print(f"  {ln}")
        return 1

    write_baton(root, track, baton, stamp_head=True)
    append_jsonl(
        root / ".vibe" / "history.jsonl",
        {"event": "end", "track": track, "goal": baton.get("active_goal", ""), "did": baton.get("last_did", ""), "next": baton.get("next_step", ""), "at": now_iso()},
    )
    sync = check_remote_sync(root, do_fetch=False)
    mine_dirty, other_dirty = partition_dirty(cfg, sync["dirty"], track)
    lessons = read_jsonl(root / ".vibe" / "lessons.jsonl")
    my_lessons = [l for l in lessons if not is_multi_track(cfg) or l.get("track") == track]

    print(f"✅ `/end` guards green for `{track}` ({'; '.join(notes)})")
    if mine_dirty:
        print("Files to stage & commit explicitly (never `git add -A`):")
        for p in mine_dirty:
            print(f"  git add -- \"{p}\"")
        subj = f"Session ({track}): {baton.get('last_did') or 'wrap'}" if is_multi_track(cfg) else f"Session: {baton.get('last_did') or 'wrap'}"
        print(f"Suggested commit: `{subj[:72]}` (push_policy: {cfg.get('push_policy', 'ask')})")
    if other_dirty:
        print(f"Leave untouched ({other_dirty} dirty file(s) owned by other tracks).")
    if my_lessons:
        print(f"📚 {len(my_lessons)} queued `*kbdoc` lesson(s) ready — spawn background KB subagent, then run `python .vibe/vibe.py lessons --pop <IDs>`.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="vibe", allow_abbrev=False, description="Baton + Vault session harness CLI")
    p.add_argument("--root", help="Explicit project root directory")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init")
    s.add_argument("--name", default="")
    s.add_argument("--check-cmd", default=None)
    s.add_argument("--tracks", default="", help="Comma list name:prefix:own1;own2")

    s = sub.add_parser("start")
    s.add_argument("--no-fetch", action="store_true")
    s.add_argument("--session-id", default="")

    for cname, is_cmp in (("load", False), ("compact", True)):
        s = sub.add_parser(cname)
        s.add_argument("track", nargs="?", default=None)
        s.add_argument("--track", dest="track_flag", default=None)
        s.add_argument("--fetch", action="store_true")
        s.add_argument("--session-id", default="")
        s.set_defaults(compact=is_cmp)

    s = sub.add_parser("save")
    for flg in ("--track", "--goal", "--did", "--if-fails", "--doc", "--status", "--confirm"):
        s.add_argument(flg, default=None)
    s.add_argument("--next", dest="next_step", default=None)
    for flg in ("--context", "--add-context", "--files", "--add-blocker", "--remove-blocker"):
        s.add_argument(flg, action="append", default=None)
    s.add_argument("--clear-context", action="store_true")
    s.add_argument("--ack-pings", action="store_true")

    s = sub.add_parser("ping")
    s.add_argument("to_track")
    s.add_argument("message")
    s.add_argument("--from", dest="from_track", default=None)

    s = sub.add_parser("defer")
    s.add_argument("title")
    s.add_argument("--track", default=None)
    s.add_argument("--kind", choices=["task", "bug", "idea", "decide"], default=None)
    s.add_argument("--body", default="")
    s.add_argument("--until", default="")
    s.add_argument("--id", default="")
    s.add_argument("--blocker", action="store_true")

    s = sub.add_parser("show")
    s.add_argument("ids", nargs="+")

    s = sub.add_parser("list")
    s.add_argument("--track", default=None)
    s.add_argument("--status", choices=["open", "parked", "done", "all"], default="open")
    s.add_argument("--all", dest="all_tracks", action="store_true")

    for op in ("done", "park", "unpark", "retag", "kind", "note", "pick", "unpick"):
        s = sub.add_parser(op)
        s.add_argument("id")
        if op in ("pick", "unpick"):
            s.add_argument("--track", default=None)
        if op == "done":
            s.add_argument("--reason", default="")
        elif op == "park":
            s.add_argument("--until", required=True)
        elif op == "retag":
            s.add_argument("--to", dest="to_track", required=True)
        elif op == "kind":
            s.add_argument("kind", choices=["task", "bug", "idea", "decide"])
        elif op == "note":
            s.add_argument("text")
            s.add_argument("--track", default=None)

    s = sub.add_parser("lesson")
    s.add_argument("text")
    s.add_argument("--track", default=None)

    s = sub.add_parser("lessons")
    s.add_argument("--track", default=None)
    s.add_argument("--pop", default="")

    s = sub.add_parser("check")
    s.add_argument("--track", default=None)
    s.add_argument("--force", action="store_true")

    s = sub.add_parser("guards")
    s.add_argument("--track", default=None)
    s.add_argument("--all", dest="all_files", action="store_true")
    s.add_argument("--history", action="store_true")

    s = sub.add_parser("finish")
    s.add_argument("--track", default=None)
    s.add_argument("--summary", required=True)
    s.add_argument("--activate", default="")

    s = sub.add_parser("end")
    for flg in ("--track", "--did", "--if-fails", "--doc", "--status", "--confirm"):
        s.add_argument(flg, default=None)
    s.add_argument("--next", dest="next_step", default=None)
    s.add_argument("--skip-check", action="store_true")

    s = sub.add_parser("board")
    s.add_argument("--track", default=None)

    sub.add_parser("status")
    return p


def main() -> None:
    configure_utf8()
    args = build_parser().parse_args()
    root = find_project_root(args.root)
    cfg, _ = load_config(root)

    if args.cmd == "init":
        sys.exit(cmd_init(root, args))
    if args.cmd in ("load", "compact"):
        args.track = args.track_flag or args.track
        sys.exit(cmd_load(root, cfg, args))
    if args.cmd == "start":
        sys.exit(cmd_start(root, cfg, args))
    if args.cmd == "save":
        sys.exit(cmd_save(root, cfg, args))
    if args.cmd == "ping":
        sys.exit(cmd_ping(root, cfg, args))
    if args.cmd == "defer":
        sys.exit(cmd_defer(root, cfg, _require_track(root, cfg, args.track), args))
    if args.cmd == "list":
        sys.exit(cmd_list(root, cfg, args))
    if args.cmd == "show":
        sys.exit(cmd_show(root, args))
    if args.cmd in ("pick", "unpick"):
        args.track = _require_track(root, cfg, args.track)  # a session picks for its own track unless told
    if args.cmd in ("done", "park", "unpark", "retag", "kind", "note", "pick", "unpick"):
        sys.exit(cmd_mutate_vault(root, cfg, args, args.cmd))
    if args.cmd == "board":
        sys.exit(cmd_board(root, cfg, args))
    if args.cmd in ("lesson", "lessons"):
        t = _require_track(root, cfg, args.track) if getattr(args, "text", None) else resolve_track(cfg, args.track)
        sys.exit(cmd_lesson(root, t, args))
    if args.cmd == "check":
        ok, lines = run_check_commands(root, cfg, track=_require_track(root, cfg, args.track), reuse_receipt=not args.force)
        print("\n".join(lines))
        sys.exit(0 if ok else 1)
    if args.cmd == "guards":
        t = resolve_track(cfg, args.track) if args.track else None
        ok_s, s_ln = scan_secrets(root, history=args.history)
        c_res = check_file_caps(root, cfg, track=t, all_files=args.all_files)
        ok_i, i_ln = check_codebase_index(root, cfg, track=t)
        print("\n".join([*s_ln, *c_res["lines"], *i_ln]))
        sys.exit(0 if (ok_s and c_res["ok"] and ok_i) else 1)
    if args.cmd == "finish":
        sys.exit(cmd_finish(root, cfg, args))
    if args.cmd == "end":
        sys.exit(cmd_end(root, cfg, args))
    if args.cmd == "status":
        args.no_fetch, args.session_id = True, ""
        cmd_start(root, cfg, args)
        print()
        cmd_list(root, cfg, argparse.Namespace(track=None, status="open", all_tracks=True))


if __name__ == "__main__":
    try:
        main()
    except TimeoutError as exc:  # another vibe command held the Vault's lock for the whole wait
        sys.stderr.write(f"{exc}\n")
        sys.exit(1)
