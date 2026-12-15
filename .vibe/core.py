#!/usr/bin/env python3
"""
Core data & Git inspection engine for vibe-harness ("Baton + Vault").

Three strict memory buckets, zero overlap:
  1. Baton (.vibe/batons/<track>.json): ONLY active thread state (~2KB), loaded at start.
  2. Vault (.vibe/vault.jsonl): Deferred tasks, bugs, ideas, parked items & unrelated DECIDE calls.
     NEVER injected at session start unless explicitly attached as an active blocker.
  3. Permanent docs (AGENTS.md, DECISIONS.md, CODEBASE_INDEX.md): Read on demand.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import secrets
import subprocess
import sys
from typing import Any

if sys.version_info < (3, 10):
    # Said plainly, before an older Python fails somewhere obscure (a Mac's own `python3` is 3.9: 2026-12-15).
    sys.exit(
        f"vibe-harness needs Python 3.10 or newer; this is {sys.version.split()[0]} ({sys.executable}). "
        "On a Mac, `python3` is often the system's 3.9: run `python`, or install a newer one (`uv python install 3.12`)."
    )

DEFAULT_CONFIG: dict[str, Any] = {
    "project_name": "",
    "check_command": "",
    "push_policy": "ask",
    "protected_branches": [],
    "secret_scan": True,
    "codebase_index": True,
    "index_skip_prefixes": [],
    "index_skip_suffixes": [],
    "version_files": [],
    "file_caps": {
        "soft": 500,
        "hard": 800,
        "extensions": [
            ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
            ".py", ".rs", ".kt", ".kts", ".swift", ".java", ".go",
            ".css", ".scss", ".html", ".vue", ".svelte",
        ],
        "skip_prefixes": [],
        "twin_exempt": [],
    },
    "tracks": [],
    "shared_paths": [],
    "shared_owner": "",
}

BUILTIN_SKIP_PREFIXES = (
    ".git/", ".vibe/", ".claude/", ".agents/", ".agent/",
    "node_modules/", "dist/", "build/", "target/", ".next/",
    "__pycache__/", ".gradle/", ".idea/", ".vscode/", "coverage/",
)


def configure_utf8() -> None:
    """Prevent cp1252 crashes on Windows consoles and pipes."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def today_str() -> str:
    return dt.date.today().isoformat()


def find_project_root(explicit: str | None = None) -> pathlib.Path:
    if explicit:
        return pathlib.Path(explicit).resolve()
    for env_key in ("VIBE_PROJECT_DIR", "CLAUDE_PROJECT_DIR"):
        val = os.environ.get(env_key, "").strip()
        if val and pathlib.Path(val).is_dir():
            return pathlib.Path(val).resolve()
    here = pathlib.Path(__file__).resolve()
    if here.parent.name == ".vibe":
        return here.parent.parent
    cwd = pathlib.Path.cwd().resolve()
    for p in (cwd, *cwd.parents):
        if (p / ".vibe").is_dir() or (p / ".git").exists():
            return p
    return cwd


def load_config(root: pathlib.Path) -> tuple[dict[str, Any], bool]:
    cfg_path = root / ".vibe" / "config.json"
    merged = json.loads(json.dumps(DEFAULT_CONFIG))
    if not cfg_path.is_file():
        return merged, False
    try:
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return merged, False
    for k, v in raw.items():
        if str(k).startswith("$"):
            continue
        if isinstance(v, dict) and isinstance(merged.get(k), dict):
            merged[k].update({sk: sv for sk, sv in v.items() if not str(sk).startswith("$")})
        else:
            merged[k] = v
    return merged, True


def is_multi_track(cfg: dict[str, Any]) -> bool:
    return len(cfg.get("tracks") or []) >= 2


def track_map(cfg: dict[str, Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for t in cfg.get("tracks") or []:
        name = str(t.get("name") or "").strip().lower()
        if name:
            out[name] = t
    return out


def resolve_track(cfg: dict[str, Any], raw: str | None) -> str | None:
    if not is_multi_track(cfg):
        tracks = cfg.get("tracks") or []
        return str(tracks[0]["name"]).lower() if tracks else "main"
    if not raw:
        return None
    needle = raw.strip().lower()
    for t in cfg.get("tracks") or []:
        name = str(t.get("name") or "").strip().lower()
        aliases = [str(a).strip().lower() for a in (t.get("aliases") or [])]
        prefix = str(t.get("prefix") or "").strip().lower()
        if needle == name or needle in aliases or (prefix and needle == prefix):
            return name
    return None


def track_prefix(cfg: dict[str, Any], track: str) -> str:
    t = track_map(cfg).get(track.lower())
    if t and t.get("prefix"):
        return str(t["prefix"]).strip().upper()
    return track[:1].upper() if is_multi_track(cfg) else "V"


def norm_prefix(p: str) -> str:
    s = p.strip().replace("\\", "/").lstrip("/")
    return s if s.endswith("/") else s + "/"


def skip_prefixes(cfg: dict[str, Any]) -> list[str]:
    extra = [norm_prefix(str(x)) for x in (cfg.get("index_skip_prefixes") or []) if str(x).strip()]
    return list(BUILTIN_SKIP_PREFIXES) + extra


def path_owner(cfg: dict[str, Any], rel_posix: str) -> tuple[str, str]:
    """Returns ('track', track_name) | ('shared', '') | ('unowned', '')."""
    rel = rel_posix.replace("\\", "/").lstrip("/")
    m_baton = re.match(r"^\.vibe/batons/([a-z0-9_-]+)\.json$", rel, re.IGNORECASE)
    if m_baton:
        b_track = m_baton.group(1).lower()
        if b_track in track_map(cfg):
            return "track", b_track
    for t in cfg.get("tracks") or []:
        name = str(t.get("name") or "").strip().lower()
        for own in t.get("owns") or []:
            p = norm_prefix(str(own))
            if rel == p.rstrip("/") or rel.startswith(p):
                return "track", name
    for sp in cfg.get("shared_paths") or []:
        p = norm_prefix(str(sp))
        if rel == p.rstrip("/") or rel.startswith(p):
            return "shared", ""
    return "unowned", ""


# --- Git & Live Repo Truth ---------------------------------------------------

def git_run(root: pathlib.Path, *args: str, timeout: int = 15) -> tuple[int, str]:
    try:
        # No window of its own, ever: called from a program that has no console (the board's
        # helper), Windows otherwise opens a terminal window for every single git command.
        r = subprocess.run(
            ["git", *args], cwd=str(root), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return r.returncode, r.stdout.rstrip("\r\n")
    except (OSError, subprocess.SubprocessError):
        return 1, ""


def head_sha(root: pathlib.Path, short: bool = False) -> str:
    flag = "--short" if short else "HEAD"
    args = ("rev-parse", "--short", "HEAD") if short else ("rev-parse", "HEAD")
    rc, out = git_run(root, *args)
    return out.strip() if rc == 0 else ""


def check_branch_guard(root: pathlib.Path, cfg: dict[str, Any]) -> str | None:
    """Returns an error message if inside a forbidden worktree or protected branch."""
    norm = str(root).replace("\\", "/")
    if "/.claude/worktrees/" in norm:
        return f"Forbidden worktree checkout `{norm}`. Run directly in the main project folder."
    rc, branch = git_run(root, "rev-parse", "--abbrev-ref", "HEAD")
    if rc == 0:
        b = branch.strip()
        if b.startswith("claude/"):
            return f"Forbidden worktree branch `{b}`. Switch to your main working branch."
        protected = {str(x).strip().lower() for x in (cfg.get("protected_branches") or [])}
        if b.lower() in protected:
            return f"Branch `{b}` is listed in `protected_branches` and must not receive commits."
    return None


def check_remote_sync(root: pathlib.Path, do_fetch: bool = True) -> dict[str, Any]:
    """Fetches origin (optional) and inspects ahead/behind/dirty state."""
    fetch_ok = False
    if do_fetch:
        rc, _ = git_run(root, "fetch", "origin", "--prune", timeout=20)
        fetch_ok = rc == 0
    git_run(root, "update-index", "--really-refresh")
    _, status_out = git_run(root, "status", "--porcelain", "-uall")
    dirty = [
        ln[3:].split(" -> ")[-1].strip().strip('"').replace("\\", "/")
        for ln in status_out.splitlines() if len(ln) >= 4
    ]
    behind = ahead = 0
    rc, counts = git_run(root, "rev-list", "--left-right", "--count", "HEAD...@{u}")
    if rc == 0 and "\t" in counts:
        left, right = counts.split("\t", 1)
        ahead, behind = int(left or 0), int(right or 0)
    return {
        "fetch_ok": fetch_ok,
        "ahead": ahead,
        "behind": behind,
        "dirty": dirty,
        "head_short": head_sha(root, short=True),
    }


def discover_versions(root: pathlib.Path, cfg: dict[str, Any], track: str | None = None) -> list[str]:
    """Extracts live version strings from manifests & git tags so prose never drifts."""
    candidates: list[pathlib.Path] = []
    configured = cfg.get("version_files") or []
    if configured:
        candidates.extend(root / str(p) for p in configured)
    else:
        search_dirs = [root]
        if track and is_multi_track(cfg):
            t_info = track_map(cfg).get(track, {})
            for own in t_info.get("owns") or []:
                d = root / str(own).strip("/")
                if d.is_dir():
                    search_dirs.append(d)
        names = ("package.json", "tauri.conf.json", "Cargo.toml", "pyproject.toml", "build.gradle.kts", "build.gradle")
        for d in search_dirs:
            for name in names:
                p = d / name
                if p.is_file() and p not in candidates:
                    candidates.append(p)
            for sub in ("src-tauri/tauri.conf.json", "app/build.gradle.kts", "app/build.gradle"):
                p = d / sub
                if p.is_file() and p not in candidates:
                    candidates.append(p)

    found: list[str] = []
    for p in candidates[:6]:
        try:
            text = p.read_text(encoding="utf-8")
            rel = p.relative_to(root).as_posix()
            ver = ""
            if p.suffix == ".json":
                ver = str(json.loads(text).get("version") or "")
            elif p.name in ("Cargo.toml", "pyproject.toml"):
                m = re.search(r'(?m)^version\s*=\s*"([^"]+)"', text)
                ver = m.group(1) if m else ""
            elif "gradle" in p.name:
                m = re.search(r'versionName\s*=?\s*"([^"]+)"', text)
                ver = m.group(1) if m else ""
            if ver:
                found.append(f"{rel}={ver}")
        except (OSError, ValueError):
            continue
    rc, tag = git_run(root, "describe", "--tags", "--abbrev=0")
    if rc == 0 and tag.strip():
        found.append(f"tag={tag.strip()}")
    return found


# --- Baton (.vibe/batons/<track>.json) ---------------------------------------

def baton_path(root: pathlib.Path, track: str) -> pathlib.Path:
    return root / ".vibe" / "batons" / f"{track.lower()}.json"


def default_baton(track: str) -> dict[str, Any]:
    return {
        "track": track.lower(),
        "active_goal": "",
        "ephemeral_context": [],
        "thread_doc": "",
        "status": "",
        "last_did": "",
        "next_step": "",
        "if_fails": "",
        "confirm": "",
        "active_files": [],
        "blockers": [],
        "picks": [],
        "pings": [],
        "checkpoint_commit": "",
        "updated_at": "",
    }


def read_baton(root: pathlib.Path, track: str) -> dict[str, Any]:
    base = default_baton(track)
    p = baton_path(root, track)
    if not p.is_file():
        return base
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            base.update(data)
    except (OSError, ValueError):
        pass
    return base


def write_baton(root: pathlib.Path, track: str, baton: dict[str, Any], stamp_head: bool = True) -> dict[str, Any]:
    p = baton_path(root, track)
    p.parent.mkdir(parents=True, exist_ok=True)
    baton["track"] = track.lower()
    baton["updated_at"] = now_iso()
    if stamp_head:
        sha = head_sha(root)
        if sha:
            baton["checkpoint_commit"] = sha
        # The track has saved for itself: the watermark a migration set no longer applies.
        baton.pop("imported", None)
    p.write_text(json.dumps(baton, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return baton


def unwrapped_commits(root: pathlib.Path, cfg: dict[str, Any], track: str, baton: dict[str, Any]) -> list[str]:
    """Commits on this track's paths newer than the baton's true commit watermark.

    Uses the newer of `checkpoint_commit` and the commit that last modified the
    baton file itself — so committing code + baton together in one Pause-Point or
    wrap commit never triggers a false unwrapped alarm, while closing a window
    after code commits catches 100% of unwrapped work.
    """
    b_rel = f".vibe/batons/{track.lower()}.json"
    cp = str(baton.get("checkpoint_commit") or "").strip()
    if baton.get("imported") and cp:
        # A migration stamped this baton at the track's last handoff, not at the
        # migration commit, so work that last session never wrapped stays visible
        # until the track saves for itself.
        watermark = cp
    else:
        rc, baton_commit = git_run(root, "log", "-1", "--format=%H", "--", b_rel)
        watermark = baton_commit.strip() if (rc == 0 and baton_commit.strip()) else cp
        if not watermark:
            return []
        # If checkpoint_commit is strictly newer than baton_commit (e.g. baton saved on disk, not yet committed), prefer it:
        if cp and cp != watermark:
            rc_anc, _ = git_run(root, "merge-base", "--is-ancestor", watermark, cp)
            if rc_anc == 0:
                watermark = cp

    pathspecs: list[str] = []
    if is_multi_track(cfg):
        t_info = track_map(cfg).get(track, {})
        pathspecs = [str(p).strip("/") for p in (t_info.get("owns") or []) if str(p).strip("/")]
        if not pathspecs:
            return []
    args = ["log", "--oneline", "--no-decorate", f"{watermark}..HEAD"]
    if pathspecs:
        args.extend(["--", *pathspecs])
    else:
        args.extend(["--", ".", ":(exclude).vibe"])
    rc, out = git_run(root, *args)
    return [ln.strip() for ln in out.splitlines() if ln.strip()] if rc == 0 else []


# --- Session State (.vibe/.local/) -------------------------------------------

def local_dir(root: pathlib.Path) -> pathlib.Path:
    d = root / ".vibe" / ".local"
    d.mkdir(parents=True, exist_ok=True)
    return d


def record_active_session(root: pathlib.Path, track: str, session_id: str = "") -> None:
    t = track.lower()
    base = local_dir(root)
    payload = {"track": t, "started_commit": head_sha(root), "loaded_at": now_iso()}
    t_file = base / f"session-{t}.json"
    # Keep original started_commit if reloading mid-session on the same day:
    if t_file.is_file():
        try:
            prev = json.loads(t_file.read_text(encoding="utf-8"))
            if str(prev.get("loaded_at", ""))[:10] == today_str() and prev.get("started_commit"):
                payload["started_commit"] = prev["started_commit"]
        except (OSError, ValueError):
            pass
    t_file.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    (base / "last_session.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    if session_id:
        by_id = base / "by-id"
        by_id.mkdir(parents=True, exist_ok=True)
        safe = re.sub(r"[^A-Za-z0-9_.-]", "_", session_id)[:80]
        (by_id / f"{safe}.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def read_active_session(root: pathlib.Path, track: str | None = None, session_id: str = "") -> dict[str, Any]:
    base = local_dir(root)
    if session_id:
        safe = re.sub(r"[^A-Za-z0-9_.-]", "_", session_id)[:80]
        p = base / "by-id" / f"{safe}.json"
        if p.is_file():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                pass
    if track:
        p = base / f"session-{track.lower()}.json"
        if p.is_file():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                pass
    p = base / "last_session.json"
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    return {}


# --- Vault (.vibe/vault.jsonl) & Lessons & History ---------------------------

def read_jsonl(path: pathlib.Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    items: list[dict[str, Any]] = []
    try:
        for ln in path.read_text(encoding="utf-8").splitlines():
            s = ln.strip()
            if s:
                items.append(json.loads(s))
    except (OSError, ValueError):
        pass
    return items


def write_jsonl(path: pathlib.Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    path.write_text(body, encoding="utf-8", newline="\n")


def append_jsonl(path: pathlib.Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def mint_vault_id(prefix: str, title: str, existing_ids: set[str]) -> str:
    """Collision-free short hash ID (e.g. D-7f3a) safe across parallel tracks & machines."""
    upper_existing = {x.upper() for x in existing_ids}
    for _ in range(20):
        digest = hashlib.sha1(f"{title}:{now_iso()}:{secrets.token_hex(4)}".encode("utf-8")).hexdigest()[:4]
        cand = f"{prefix.upper()}-{digest}"
        if cand.upper() not in upper_existing:
            return cand
    return f"{prefix.upper()}-{secrets.token_hex(3)}"
