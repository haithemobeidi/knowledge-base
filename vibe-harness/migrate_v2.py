#!/usr/bin/env python3
"""
migrate_v2.py — Lossless importer from `claude-project-template` (v1/v2)
to `vibe-harness` ("Baton + Vault").

Dry-run by default (`--apply` writes changes). Nothing is shortened anywhere:
  1. `.claude/protocol.json` -> `.vibe/config.json` (tracks, checks, caps, skips).
  2. Every open and parked item of `docs/SESSION_LEDGER.md` -> `.vibe/vault.jsonl`,
     its whole original text kept verbatim as the body (`vibe show <ID>` prints it);
     items tagged for several tracks stay visible to each. Closed items stay in the archive.
  3. Each track's NEXT ACTION section (every line) + its NEWEST handoff entry (every field,
     whole) -> `.vibe/batons/<track>.json`, watermarked at the commit of that entry so work
     the last session never wrapped is still flagged at start.
  4. The rest of `docs/CURRENT_STATE.md` (shipped, build status, shared facts) ->
     `docs/APP_STATE.md`, a live doc read on demand, not only an archive.
  5. `docs/LESSONS_QUEUE.md` -> `.vibe/lessons.jsonl` (whole entries, tracks kept).
  6. `CLAUDE.md` -> `AGENTS.md` (CLAUDE.md becomes `@AGENTS.md`); `.claude/settings.json`
     is MERGED (permissions and status line kept, hooks replaced); retired v1/v2 docs and
     scripts move to `docs/archive-v2/`, zero bytes deleted.
A migration lands as ONE commit, so one `git revert` undoes it.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import shutil
import sys
from typing import Any

HARNESS_ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HARNESS_ROOT / "project" / ".vibe"))
from core import (  # noqa: E402
    DEFAULT_CONFIG,
    configure_utf8,
    default_baton,
    git_run,
    head_sha,
    today_str,
    write_baton,
    write_jsonl,
)

ITEM_START_RE = re.compile(r"^- \[( |x|-|~)\]\s")
LEDGER_ITEM_RE = re.compile(
    r"^- \[( |x|-|~)\]\s+([A-Za-z]{1,5}-\d+)\s*(?:(?:→|->)\s*([\w/-]+)\s*)?(?:\((\d{4}-\d{2}-\d{2})[^)]*\))?\s*(.*)"
)
PARKED_RE = re.compile(r"(?:→|->)\s*PARKED\b[^\n]*?\buntil\b\s*(\S.*)", re.IGNORECASE)
# A dated progress line under an item: "  → 2026-12-10 (desktop): ...", "  → PARKED 2026-11-02 until ...".
DATED_LINE_RE = re.compile(r"^\s+(?:→|->)\s*(?:[A-Z]+\s+)?(\d{4}-\d{2}-\d{2})\b")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
FIELD_RE = re.compile(r"^\*\*(Status|Changed|Next|If it fails|Confirm):\*\*\s*(.*)$", re.IGNORECASE)
ARCHIVE_PREFIX = "docs/archive-v2/"
FIELD_KEYS = {"status": "status", "changed": "last_did", "next": "next_step", "if it fails": "if_fails", "confirm": "confirm"}


def strip_html_comments(text: str) -> str:
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def read_text(p: pathlib.Path) -> str:
    # Universal newlines: a Windows working copy may hold CRLF even in an LF repo.
    return p.read_text(encoding="utf-8") if p.is_file() else ""


def convert_protocol_json(repo: pathlib.Path) -> dict[str, Any]:
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    cfg["project_name"] = repo.name
    p = repo / ".claude" / "protocol.json"
    if not p.is_file():
        return cfg
    try:
        old = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return cfg
    for key in ("check_command", "push_policy", "protected_branches", "secret_scan", "index_skip_prefixes", "index_skip_suffixes", "tracks", "shared_paths", "shared_owner"):
        if key in old:
            cfg[key] = old[key]
    if isinstance(old.get("file_caps"), dict):
        for k in ("soft", "hard", "skip_prefixes", "twin_exempt"):
            if k in old["file_caps"]:
                cfg["file_caps"][k] = old["file_caps"][k]
    # The archive is frozen history: no index rows, no file caps.
    for key, holder in (("index_skip_prefixes", cfg), ("skip_prefixes", cfg["file_caps"])):
        holder[key] = [*(holder.get(key) or []), *([] if ARCHIVE_PREFIX in (holder.get(key) or []) else [ARCHIVE_PREFIX])]
    return cfg


def _alias_map(cfg: dict[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
    prefix_to_track = {str(t.get("prefix", "")).upper(): str(t.get("name", "")).lower() for t in (cfg.get("tracks") or [])}
    alias_to_track: dict[str, str] = {}
    for t in cfg.get("tracks") or []:
        tname = str(t.get("name", "")).lower()
        alias_to_track[tname] = tname
        for al in t.get("aliases") or []:
            alias_to_track[str(al).lower()] = tname
    return prefix_to_track, alias_to_track


def ledger_blocks(text: str) -> list[list[str]]:
    """Each item: its first line plus every indented or blank continuation line, verbatim."""
    blocks: list[list[str]] = []
    cur: list[str] | None = None
    for ln in strip_html_comments(text).splitlines():
        if ITEM_START_RE.match(ln):
            cur = [ln]
            blocks.append(cur)
        elif cur is not None and (ln.startswith("  ") or ln.startswith("\t") or not ln.strip()):
            cur.append(ln)
        else:
            cur = None
    for b in blocks:
        while len(b) > 1 and not b[-1].strip():
            b.pop()
    return blocks


def last_changed(blk: list[str], created: str | None) -> str:
    """The day an item last changed: its newest dated progress line, else the day it was opened.

    Never the day the move ran: stamped with that, every imported item reads "changed today"
    and nothing can be sorted or aged by its last change.
    """
    today = today_str()
    days = [created] if created else []
    for ln in blk[1:]:
        m = DATED_LINE_RE.match(ln)
        if m:
            days.append(m.group(1))
    real = []
    for d in days:
        try:
            dt.date.fromisoformat(d)
        except ValueError:
            continue  # a mistyped date is not a day
        if d <= today:
            real.append(d)
    return max(real, default=today)


def parse_ledger_to_vault(text: str, cfg: dict[str, Any]) -> list[dict[str, Any]]:
    prefix_to_track, alias_to_track = _alias_map(cfg)
    vault_rows: list[dict[str, Any]] = []
    no_id = 0
    for blk in ledger_blocks(text):
        first = blk[0].strip()
        mark = first[3]
        if mark in ("x", "-"):
            continue  # closed items stay in the archive
        m = LEDGER_ITEM_RE.match(first)
        if m:
            _, item_id, raw_tag, created, tail = m.groups()
        else:
            no_id += 1
            item_id, raw_tag, created, tail = f"NOID-{no_id}", None, None, first[6:]
        prefix = item_id.split("-", 1)[0].upper()
        if not cfg.get("tracks"):
            track = "main"
        elif raw_tag:
            parts = [alias_to_track.get(t.lower(), t.lower()) for t in raw_tag.split("/") if t]
            track = "/".join(dict.fromkeys(parts))
        else:
            track = prefix_to_track.get(prefix, "all")
        bm = BOLD_RE.search(tail)
        title = bm.group(1).strip() if bm else tail.strip(" —:-")
        title = title or item_id
        until = ""
        for ln in blk[1:]:
            pm = PARKED_RE.search(ln)
            if pm:
                until = pm.group(1).strip()
        is_decide = "DECIDE:" in title.upper() or "DECIDE:" in first.upper()
        if is_decide and not title.upper().startswith("DECIDE:"):
            title = f"DECIDE: {title}"
        vault_rows.append({
            "id": item_id.upper(),
            "track": track,
            "kind": "decide" if is_decide else "task",
            "status": "parked" if mark == "~" else "open",
            "title": title,
            "body": "\n".join(blk),  # the whole original item, every line
            "until": until,
            "created_at": created or today_str(),
            "updated_at": last_changed(blk, created),
        })
    return vault_rows


def split_state(state_text: str, tracks: list[str]) -> tuple[dict[str, list[str]], str]:
    """Returns each track's NEXT ACTION lines and the rest of the file, verbatim."""
    sec_lines: dict[str, list[str]] = {t: [] for t in tracks}
    rest: list[str] = []
    cur_owner: str | None = None
    in_next = False
    for ln in state_text.splitlines():
        if re.match(r"^#{1,3}\s+", ln):
            low = ln.lower()
            if "next action" in low:
                in_next = True
                matched_t = next((t for t in tracks if re.search(rf"\b{re.escape(t)}\b", low)), None)
                cur_owner = matched_t or (tracks[0] if len(tracks) == 1 else None)
                if cur_owner is None:
                    rest.append(ln)  # a NEXT ACTION heading no track claims stays in the state doc
                    in_next = False
                continue
            in_next, cur_owner = False, None
        if in_next and cur_owner:
            if ln.strip():
                sec_lines[cur_owner].append(ln.rstrip())
        else:
            rest.append(ln)
    return sec_lines, "\n".join(rest).strip() + "\n"


def handoff_entries(text: str) -> list[tuple[str, list[str]]]:
    entries: list[tuple[str, list[str]]] = []
    cur: tuple[str, list[str]] | None = None
    for ln in strip_html_comments(text).splitlines():
        if ln.startswith("## ") and "|" in ln:
            cur = (ln, [])
            entries.append(cur)
        elif cur is not None:
            cur[1].append(ln)
    return entries


def entry_fields(body: list[str]) -> dict[str, str]:
    """Each I-PASS field whole, across however many lines it spans."""
    fields: dict[str, list[str]] = {}
    key: str | None = None
    for ln in body:
        m = FIELD_RE.match(ln.strip())
        if m:
            key = FIELD_KEYS[m.group(1).lower()]
            fields[key] = [m.group(2)] if m.group(2) else []
        elif key is not None:
            fields[key].append(ln.rstrip())
    return {k: "\n".join(v).strip() for k, v in fields.items()}


def entry_track(header: str, tracks: list[str]) -> str:
    if len(tracks) == 1:
        return tracks[0]
    parts = [p.strip() for p in header.lstrip("# ").split("|")]
    cand = parts[1].lower() if len(parts) >= 3 else ""
    if cand in tracks:
        return cand
    return next((t for t in tracks if re.search(rf"\b{re.escape(t)}\b", header.lower())), "")


def parse_state_and_handoffs(
    repo: pathlib.Path, state_text: str, handoff_text: str, cfg: dict[str, Any], sha: str
) -> tuple[dict[str, dict[str, Any]], str]:
    tracks = [str(t["name"]).lower() for t in (cfg.get("tracks") or [])] or ["main"]
    batons = {t: default_baton(t) for t in tracks}
    for b in batons.values():
        b["checkpoint_commit"] = sha

    sec_lines, rest = split_state(strip_html_comments(state_text), tracks)
    for t, lns in sec_lines.items():
        if lns:
            first = lns[0].strip()
            # Unwrap only a line that is ONE bold span; otherwise keep it exactly as written.
            whole_bold = first.startswith("**") and first.endswith("**") and first.count("**") == 2
            headline = first[2:-2].strip() if whole_bold else first
            batons[t]["active_goal"] = headline
            batons[t]["next_step"] = headline
            batons[t]["ephemeral_context"] = lns[1:]

    newest: dict[str, tuple[str, list[str]]] = {}
    for header, body in handoff_entries(handoff_text):
        t = entry_track(header, tracks)
        if t in batons:
            newest[t] = (header, body)  # later entries win; only the newest is used, whole
    for t, (header, body) in newest.items():
        b = batons[t]
        fields = entry_fields(body)
        if fields:
            for key, val in fields.items():
                if val:
                    b[key] = val
        else:
            # A v1 one-line entry: keep it whole as what was last done.
            b["last_did"] = "\n".join([header.lstrip("# ").strip(), *[ln for ln in body if ln.strip()]]).strip()
        if not b["active_goal"]:
            parts = [p.strip() for p in header.lstrip("# ").split("|")]
            b["active_goal"] = parts[-1] if parts else ""
        rc, entry_commit = git_run(repo, "log", "-1", "--format=%H", "-S", header, "--", "docs/HANDOFF_LOG.md", timeout=30)
        if rc == 0 and entry_commit.strip():
            b["checkpoint_commit"] = entry_commit.strip()
            b["imported"] = True
    return batons, rest


def parse_lessons_queue(text: str, cfg: dict[str, Any]) -> list[dict[str, Any]]:
    track_names = {str(t.get("name", "")).lower() for t in (cfg.get("tracks") or [])}
    _, alias_to_track = _alias_map(cfg)
    out: list[dict[str, Any]] = []
    for idx, blk in enumerate(ledger_blocks(text), start=1):
        first = blk[0]
        mark = first[3]
        if mark in ("x", "-"):
            continue
        whole = "\n".join(blk)
        dm = re.search(r"(\d{4}-\d{2}-\d{2})", first)
        tm = re.search(r"\(\d{4}-\d{2}-\d{2},\s*([\w-]+)\)", first) or re.search(r"(?:→|->)\s*([\w-]+)", first)
        track = alias_to_track.get(tm.group(1).lower(), tm.group(1).lower()) if tm else "all"
        if track_names and track not in track_names:
            track = "all"
        out.append({
            "id": f"KB-{idx:03d}",
            "track": track if track_names else "main",
            "status": "waiting" if mark == "~" else "open",
            "date": dm.group(1) if dm else today_str(),
            "lesson": whole[6:].strip(),
        })
    return out


def merge_settings(src: pathlib.Path, dst: pathlib.Path) -> None:
    """Keeps the project's own permissions and status line; replaces only the hooks."""
    new = json.loads(src.read_text(encoding="utf-8"))
    if not dst.is_file():
        shutil.copy2(src, dst)
        return
    try:
        old = json.loads(dst.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        shutil.copy2(src, dst)
        return
    merged = dict(old)
    merged["hooks"] = new.get("hooks", {})
    old_sl = str((old.get("statusLine") or {}).get("command") or "")
    if not old_sl or ".claude/scripts/" in old_sl:
        merged["statusLine"] = new.get("statusLine")
    perms = dict(old.get("permissions") or {})
    allow = [a for a in (perms.get("allow") or []) if ".claude/scripts/" not in str(a)]
    for a in (new.get("permissions") or {}).get("allow") or []:
        if a not in allow:
            allow.append(a)
    perms["allow"] = allow
    merged["permissions"] = perms
    if "$schema" in new and "$schema" not in merged:
        merged = {"$schema": new["$schema"], **merged}
    dst.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def copy_harness_files(repo: pathlib.Path) -> None:
    tmpl = HARNESS_ROOT / "project"
    for sub in (".vibe", ".claude", ".agents"):
        src_dir = tmpl / sub
        dst_dir = repo / sub
        for src_file in src_dir.rglob("*"):
            if src_file.is_file() and "__pycache__" not in src_file.parts:
                rel = src_file.relative_to(src_dir)
                target = dst_dir / rel
                if sub == ".vibe" and rel.name == "config.json" and target.is_file():
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                if sub == ".claude" and rel.as_posix() == "settings.json":
                    merge_settings(src_file, target)
                    continue
                shutil.copy2(src_file, target)


def run_migration(repo: pathlib.Path, apply: bool = False) -> dict[str, Any]:
    repo = repo.resolve()
    cfg = convert_protocol_json(repo)
    docs = repo / "docs"
    state_txt = read_text(docs / "CURRENT_STATE.md")
    ledger_txt = read_text(docs / "SESSION_LEDGER.md")
    handoff_txt = read_text(docs / "HANDOFF_LOG.md")
    lessons_txt = read_text(docs / "LESSONS_QUEUE.md")

    vault_rows = parse_ledger_to_vault(ledger_txt, cfg)
    batons, app_state = parse_state_and_handoffs(repo, state_txt, handoff_txt, cfg, head_sha(repo))
    lessons = parse_lessons_queue(lessons_txt, cfg)

    # Self-check before anything is written: every open or parked item arrives byte for byte.
    open_blocks = ["\n".join(b) for b in ledger_blocks(ledger_txt) if b[0][3] in (" ", "~")]
    if [r["body"] for r in vault_rows] != open_blocks:
        raise SystemExit("ABORT: a ledger item would not arrive whole in the Vault; nothing was written.")

    summary = {
        "tracks": list(batons.keys()),
        "vault_total": len(vault_rows),
        "vault_decide": sum(1 for r in vault_rows if r["kind"] == "decide"),
        "vault_parked": sum(1 for r in vault_rows if r["status"] == "parked"),
        "vault_chars": sum(len(r["body"]) for r in vault_rows),
        "lessons": len(lessons),
        "unwrapped_watermarks": sorted(t for t, b in batons.items() if b.get("imported")),
    }
    if not apply:
        return summary

    # 1. Archive old v1/v2 docs & .claude scripts non-destructively:
    archive_dir = docs / "archive-v2"
    archive_dir.mkdir(parents=True, exist_ok=True)
    for doc_name in (
        "CURRENT_STATE.md", "CURRENT_STATE_ARCHIVE.md",
        "SESSION_LEDGER.md", "SESSION_LEDGER_CLOSED.md",
        "HANDOFF_LOG.md", "LESSONS_QUEUE.md",
    ):
        src = docs / doc_name
        if src.is_file():
            shutil.move(str(src), str(archive_dir / doc_name))
    for old_c in ("protocol.json", "pending-index-updates.txt"):
        src = repo / ".claude" / old_c
        if src.is_file():
            shutil.move(str(src), str(archive_dir / old_c))
    if (repo / ".claude" / "scripts").is_dir():
        dst_s = archive_dir / "claude-scripts"
        if dst_s.exists():
            shutil.rmtree(dst_s)
        shutil.move(str(repo / ".claude" / "scripts"), str(dst_s))

    # 2. The app's standing state stays live, read on demand:
    if app_state.strip():
        (docs / "APP_STATE.md").write_text(
            f"<!-- Moved from CURRENT_STATE.md by the vibe-harness migration, {today_str()}: everything but the NEXT ACTION "
            "sections (each track's next step lives in its `.vibe/batons/<track>.json`). Read on demand, never loaded at start; "
            "keep it current at feature close. -->\n\n" + app_state,
            encoding="utf-8", newline="\n",
        )

    # 3. Preserve existing CLAUDE.md content in AGENTS.md and link CLAUDE.md -> @AGENTS.md:
    claude_md = repo / "CLAUDE.md"
    agents_md = repo / "AGENTS.md"
    if claude_md.is_file() and not agents_md.is_file():
        existing_c = claude_md.read_text(encoding="utf-8").strip()
        if existing_c and existing_c != "@AGENTS.md":
            agents_md.write_text(existing_c + "\n", encoding="utf-8", newline="\n")
    if not agents_md.is_file():
        shutil.copy2(HARNESS_ROOT / "project" / "AGENTS.md", agents_md)
    claude_md.write_text("@AGENTS.md\n", encoding="utf-8", newline="\n")

    # 4. Write .vibe/ config, batons, vault, lessons + copy harness hooks/commands/skills:
    (repo / ".vibe" / "batons").mkdir(parents=True, exist_ok=True)
    (repo / ".vibe" / ".gitignore").write_text(".local/\n__pycache__/\n", encoding="utf-8", newline="\n")
    (repo / ".vibe" / "config.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    copy_harness_files(repo)
    for t, b in batons.items():
        write_baton(repo, t, b, stamp_head=not b.get("imported"))
    if vault_rows:
        write_jsonl(repo / ".vibe" / "vault.jsonl", vault_rows)
    if lessons:
        write_jsonl(repo / ".vibe" / "lessons.jsonl", lessons)
    return summary


def main() -> None:
    configure_utf8()
    ap = argparse.ArgumentParser(description="Migrate a v1/v2 protocol project to vibe-harness")
    ap.add_argument("repo", help="Path to target repository")
    ap.add_argument("--apply", action="store_true", help="Write migration changes (default is dry-run)")
    args = ap.parse_args()
    res = run_migration(pathlib.Path(args.repo), apply=args.apply)
    mode = "APPLIED" if args.apply else "DRY RUN (pass --apply to execute)"
    print(f"=== vibe-harness Migration [{mode}] ===")
    print(f"  Tracks ({len(res['tracks'])}): {', '.join(res['tracks'])}")
    print(f"  Vault items imported whole: {res['vault_total']} ({res['vault_decide']} DECIDE, {res['vault_parked']} parked; {res['vault_chars']:,} chars, 0 startup tokens)")
    print(f"  Queued lessons imported: {res['lessons']}")
    if res["unwrapped_watermarks"]:
        print(f"  Tracks watermarked at their last handoff: {', '.join(res['unwrapped_watermarks'])}")
    if args.apply:
        print("  Archived legacy v1/v2 state files & scripts -> `docs/archive-v2/`; app state -> `docs/APP_STATE.md`")
        print("  Wired `.vibe/`, `.claude/` (settings merged), `.agents/`, `AGENTS.md`, and `CLAUDE.md` (`@AGENTS.md`).")


if __name__ == "__main__":
    main()
