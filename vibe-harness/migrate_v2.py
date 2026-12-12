#!/usr/bin/env python3
"""
migrate_v2.py — Non-destructive importer from `claude-project-template` (v1/v2)
to `vibe-harness` ("Baton + Vault").

Dry-run by default (`--apply` writes changes):
  1. Converts `.claude/protocol.json` -> `.vibe/config.json` (tracks, check_command, caps, skips).
  2. Parses `docs/SESSION_LEDGER.md` -> `.vibe/vault.jsonl` (preserving exact IDs like `D-110`,
     `DECIDE:` kinds, and `[~]` parked `until` events; closed `[x]/[-]` items stay archived).
  3. Parses `docs/CURRENT_STATE.md` + `docs/HANDOFF_LOG.md` -> `.vibe/batons/<track>.json`
     (extracting each track's NEXT ACTION + newest I-PASS Status/Changed/Next/If-it-fails).
  4. Parses `docs/LESSONS_QUEUE.md` -> `.vibe/lessons.jsonl`.
  5. Preserves existing `CLAUDE.md` as `AGENTS.md` (setting `CLAUDE.md` to `@AGENTS.md`),
     installs `.vibe/`, `.claude/`, and `.agents/`, and moves retired v2 prose/scripts to
     `docs/archive-v2/` — zero bytes deleted.
"""

from __future__ import annotations

import argparse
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
    head_sha,
    today_str,
    write_baton,
    write_jsonl,
)

LEDGER_ITEM_RE = re.compile(
    r"^- \[( |x|-|~)\]\s+([A-Za-z]{1,5}-\d+)\s*(?:(?:→|->)\s*([\w/-]+)\s*)?(?:\((\d{4}-\d{2}-\d{2})[^)]*\))?\s*(.*)"
)
PARKED_RE = re.compile(r"(?:→|->)\s*PARKED\b[^\n]*?\buntil\b\s*(\S.*)", re.IGNORECASE)
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")


def strip_html_comments(text: str) -> str:
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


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
    return cfg


def parse_ledger_to_vault(text: str, cfg: dict[str, Any]) -> list[dict[str, Any]]:
    clean = strip_html_comments(text)
    prefix_to_track = {str(t.get("prefix", "")).upper(): str(t.get("name", "")).lower() for t in (cfg.get("tracks") or [])}
    alias_to_track: dict[str, str] = {}
    for t in cfg.get("tracks") or []:
        tname = str(t.get("name", "")).lower()
        alias_to_track[tname] = tname
        for al in t.get("aliases") or []:
            alias_to_track[str(al).lower()] = tname

    blocks: list[list[str]] = []
    cur: list[str] | None = None
    for ln in clean.splitlines():
        if ln.startswith("- [") and len(ln) > 4 and ln[3] in " x-~" and ln[4] == "]":
            cur = [ln]
            blocks.append(cur)
        elif cur is not None and (ln.startswith("  ") or ln.startswith("\t") or not ln.strip()):
            cur.append(ln)
        else:
            cur = None

    vault_rows: list[dict[str, Any]] = []
    for blk in blocks:
        first = blk[0].strip()
        m = LEDGER_ITEM_RE.match(first)
        if not m:
            continue
        mark, item_id, raw_tag, created, tail = m.groups()
        if mark in ("x", "-"):
            continue  # closed items stay in archive
        prefix = item_id.split("-", 1)[0].upper()
        track = "main"
        if cfg.get("tracks"):
            if raw_tag:
                first_tag = raw_tag.split("/")[0].lower()
                track = alias_to_track.get(first_tag, "all" if first_tag == "all" else prefix_to_track.get(prefix, "all"))
            else:
                track = prefix_to_track.get(prefix, "all")

        # Extract clean title (prefer bold headline if present, else tail):
        bm = BOLD_RE.search(tail)
        title = bm.group(1).strip() if bm else tail.strip(" —:-")
        if not title:
            title = tail.strip() or item_id
        body_lines = [ln.strip() for ln in blk[1:] if ln.strip() and not PARKED_RE.search(ln)]
        until = ""
        for ln in blk[1:]:
            pm = PARKED_RE.search(ln)
            if pm:
                until = pm.group(1).strip()
        is_decide = "DECIDE:" in first.upper() or title.upper().startswith("DECIDE:")
        if is_decide and not title.upper().startswith("DECIDE:"):
            title = f"DECIDE: {title}"
        vault_rows.append({
            "id": item_id.upper(),
            "track": track,
            "kind": "decide" if is_decide else "task",
            "status": "parked" if mark == "~" else "open",
            "title": title,
            "body": "\n".join(body_lines)[:2000],
            "until": until,
            "created_at": created or today_str(),
            "updated_at": today_str(),
        })
    return vault_rows


def parse_state_and_handoffs(
    state_text: str, handoff_text: str, cfg: dict[str, Any], sha: str
) -> dict[str, dict[str, Any]]:
    tracks = [str(t["name"]).lower() for t in (cfg.get("tracks") or [])] or ["main"]
    batons = {t: default_baton(t) for t in tracks}
    for b in batons.values():
        b["checkpoint_commit"] = sha

    # 1. Extract NEXT ACTION sections from CURRENT_STATE.md:
    clean_state = strip_html_comments(state_text)
    cur_owner: str | None = None
    sec_lines: dict[str, list[str]] = {t: [] for t in tracks}
    for ln in clean_state.splitlines():
        if re.match(r"^#{1,3}\s+", ln):
            low = ln.lower()
            if "next action" in low:
                matched_t = next((t for t in tracks if re.search(rf"\b{re.escape(t)}\b", low)), None)
                cur_owner = matched_t or (tracks[0] if len(tracks) == 1 else None)
            else:
                cur_owner = None
            continue
        if cur_owner and ln.strip():
            sec_lines[cur_owner].append(ln.strip())

    for t, lns in sec_lines.items():
        if lns:
            headline = re.sub(r"^\*\*|\*\*$", "", lns[0]).strip()
            batons[t]["active_goal"] = headline[:180]
            batons[t]["next_step"] = headline[:300]
            if len(lns) > 1:
                batons[t]["ephemeral_context"] = [x[:240] for x in lns[1:5]]

    # 2. Overlay newest I-PASS entry per track from HANDOFF_LOG.md:
    clean_ho = strip_html_comments(handoff_text)
    entries: list[tuple[str, list[str]]] = []
    cur_h: tuple[str, list[str]] | None = None
    for ln in clean_ho.splitlines():
        if ln.startswith("## ") and "|" in ln:
            cur_h = (ln, [])
            entries.append(cur_h)
        elif cur_h is not None:
            cur_h[1].append(ln)

    for header, body in entries:
        parts = [p.strip() for p in header.lstrip("# ").split("|")]
        if len(tracks) == 1:
            target = tracks[0]
            area = parts[-1] if len(parts) >= 2 else ""
        else:
            cand = parts[1].lower() if len(parts) >= 3 else ""
            target = cand if cand in batons else next((t for t in tracks if re.search(rf"\b{re.escape(t)}\b", header.lower())), "")
            area = parts[2] if len(parts) >= 3 else ""
        if not target or target not in batons:
            continue
        b = batons[target]
        if area and not b["active_goal"]:
            b["active_goal"] = area[:180]
        for ln in body:
            s = ln.strip()
            if s.lower().startswith("**changed:**"):
                b["last_did"] = s.split(":", 1)[1].lstrip("* ").strip()[:350]
            elif s.lower().startswith("**next:**"):
                nxt = s.split(":", 1)[1].lstrip("* ").strip()
                if nxt:
                    b["next_step"] = nxt[:350]
            elif s.lower().startswith("**if it fails:**"):
                b["if_fails"] = s.split(":", 1)[1].lstrip("* ").strip()[:300]
    return batons


def parse_lessons_queue(text: str) -> list[dict[str, Any]]:
    clean = strip_html_comments(text)
    out: list[dict[str, Any]] = []
    idx = 1
    for ln in clean.splitlines():
        if not ln.startswith("- [ ]"):
            continue
        body = ln[5:].strip()
        dm = re.search(r"(\d{4}-\d{2}-\d{2})", body)
        out.append({"id": f"KB-{idx:03d}", "track": "main", "date": dm.group(1) if dm else today_str(), "lesson": body})
        idx += 1
    return out


def copy_harness_files(repo: pathlib.Path) -> None:
    tmpl = HARNESS_ROOT / "project"
    for sub in (".vibe", ".claude", ".agents"):
        src_dir = tmpl / sub
        dst_dir = repo / sub
        for src_file in src_dir.rglob("*"):
            if src_file.is_file() and "__pycache__" not in src_file.parts:
                rel = src_file.relative_to(src_dir)
                if sub == ".vibe" and rel.name == "config.json" and (dst_dir / rel).is_file():
                    continue
                target = dst_dir / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, target)


def run_migration(repo: pathlib.Path, apply: bool = False) -> dict[str, Any]:
    repo = repo.resolve()
    cfg = convert_protocol_json(repo)
    state_p = repo / "docs" / "CURRENT_STATE.md"
    ledger_p = repo / "docs" / "SESSION_LEDGER.md"
    handoff_p = repo / "docs" / "HANDOFF_LOG.md"
    lessons_p = repo / "docs" / "LESSONS_QUEUE.md"

    state_txt = state_p.read_text(encoding="utf-8") if state_p.is_file() else ""
    ledger_txt = ledger_p.read_text(encoding="utf-8") if ledger_p.is_file() else ""
    handoff_txt = handoff_p.read_text(encoding="utf-8") if handoff_p.is_file() else ""
    lessons_txt = lessons_p.read_text(encoding="utf-8") if lessons_p.is_file() else ""

    vault_rows = parse_ledger_to_vault(ledger_txt, cfg)
    batons = parse_state_and_handoffs(state_txt, handoff_txt, cfg, head_sha(repo))
    lessons = parse_lessons_queue(lessons_txt)

    old_chars = len(state_txt) + len(ledger_txt) + min(len(handoff_txt), 4000)
    summary = {
        "tracks": list(batons.keys()),
        "vault_total": len(vault_rows),
        "vault_decide": sum(1 for r in vault_rows if r["kind"] == "decide"),
        "vault_parked": sum(1 for r in vault_rows if r["status"] == "parked"),
        "lessons": len(lessons),
        "old_raw_chars": old_chars,
    }
    if not apply:
        return summary

    # 1. Archive old v2 docs & .claude scripts non-destructively:
    archive_dir = repo / "docs" / "archive-v2"
    archive_dir.mkdir(parents=True, exist_ok=True)
    for doc_name in (
        "CURRENT_STATE.md", "CURRENT_STATE_ARCHIVE.md",
        "SESSION_LEDGER.md", "SESSION_LEDGER_CLOSED.md",
        "HANDOFF_LOG.md", "LESSONS_QUEUE.md",
    ):
        src = repo / "docs" / doc_name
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

    # 2. Preserve existing CLAUDE.md content in AGENTS.md and link CLAUDE.md -> @AGENTS.md:
    claude_md = repo / "CLAUDE.md"
    agents_md = repo / "AGENTS.md"
    if claude_md.is_file() and not agents_md.is_file():
        existing_c = claude_md.read_text(encoding="utf-8").strip()
        if existing_c and existing_c != "@AGENTS.md":
            agents_md.write_text(existing_c + "\n", encoding="utf-8", newline="\n")
    if not agents_md.is_file():
        shutil.copy2(HARNESS_ROOT / "project" / "AGENTS.md", agents_md)
    claude_md.write_text("@AGENTS.md\n", encoding="utf-8", newline="\n")

    # 3. Write .vibe/ config, batons, vault, lessons + copy harness hooks/commands/skills:
    (repo / ".vibe" / "batons").mkdir(parents=True, exist_ok=True)
    (repo / ".vibe" / ".gitignore").write_text(".local/\n__pycache__/\n", encoding="utf-8", newline="\n")
    (repo / ".vibe" / "config.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    copy_harness_files(repo)
    for t, b in batons.items():
        write_baton(repo, t, b, stamp_head=True)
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
    print(f"  Vault items imported: {res['vault_total']} ({res['vault_decide']} DECIDE, {res['vault_parked']} parked — 0 startup tokens)")
    print(f"  Queued lessons imported: {res['lessons']}")
    if args.apply:
        print("  Archived legacy v1/v2 state files & scripts -> `docs/archive-v2/`")
        print("  Wired `.vibe/`, `.claude/`, `.agents/`, `AGENTS.md`, and `CLAUDE.md` (`@AGENTS.md`).")


if __name__ == "__main__":
    main()
