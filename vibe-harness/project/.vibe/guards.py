#!/usr/bin/env python3
"""
Deterministic safety guards for vibe-harness:
  1. Content-based secret scanner (working tree + reachable history)
  2. Code file-size caps (500 soft / 800 hard) + same-basename twin check (`twin_exempt`)
  3. Bidirectional `docs/CODEBASE_INDEX.md` check (missing entries + phantom rows)
  4. Fingerprinted `check_command` runner & receipt verifier (zero unearned confidence,
     zero duplicate slow builds)
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import pathlib
import re
import subprocess
from typing import Any

from core import (
    git_run,
    head_sha,
    is_multi_track,
    local_dir,
    now_iso,
    path_owner,
    skip_prefixes,
    track_map,
)

# --- 1. Secret Scanner -------------------------------------------------------

SECRET_RULES: list[tuple[str, re.Pattern[str], int | None]] = [
    ("Google API key", re.compile(r"AIza[0-9A-Za-z_\-]{35}"), None),
    ("Anthropic API key", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"), None),
    ("OpenAI API key", re.compile(r"sk-(?:proj-)?[A-Za-z0-9]{32,}"), None),
    ("GitHub token", re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"), None),
    ("AWS access key", re.compile(r"AKIA[0-9A-Z]{16}"), None),
    ("Slack token", re.compile(r"xox[abprs]-[A-Za-z0-9\-]{10,}"), None),
    ("Stripe key", re.compile(r"(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{20,}"), None),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY"), None),
    ("Keystore password", re.compile(r'"key(?:store)?Password"\s*:\s*"([^"]{4,})"'), 1),
    (
        "Bypass/shared token",
        re.compile(r"(?i)\b(?:\w*bypass_token|shared_secret|webhook_secret|session_secret)\s*[:=]\s*[\"']?([^\s\"',;]{6,})"),
        1,
    ),
    (
        "Generic API key assignment",
        re.compile(r"(?i)\b(?:api[_-]?key|apikey|secret[_-]?key|auth[_-]?token|access[_-]?token)\s*[:=]\s*[\"']?([A-Za-z0-9_\-]{20,})"),
        1,
    ),
    (
        "Database URL with password",
        re.compile(r"(?i)\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^:\s/]+:([^@\s]{4,})@"),
        1,
    ),
]

NOT_A_VALUE = re.compile(
    r"(?i)^(?:string|number|boolean|null|undefined|any|unknown|object|symbol|bigint)\b|"
    r"^(?:env|process|import|Constants|BuildConfig|System|config|opts|options|this|self)\.|"
    r"(?:api[_-]?key|apikey|token|secret|password|passwd)"
)

PLACEHOLDER = re.compile(
    r"(?i)your[_-]?\w*[_-]?(?:key|token|secret|password)|"
    r"xxx+|<[^>]+>|\$\{[^}]+\}|replace[_-]?me|changeme|example|placeholder|"
    r"dummy|sample|todo|fake|redacted|\.\.\."
)

SECRET_SKIP_PATH = re.compile(
    r"(?:^|/)(?:node_modules|\.git|\.vibe/\.local|build|dist|target|\.gradle|__pycache__|\.next)/|"
    r"\.(?:png|jpg|jpeg|gif|webp|ico|pdf|zip|7z|jar|aab|apk|keystore|jks|p12|so|dex|dll|exe|"
    r"ttf|otf|woff2?|mp4|webm|mp3|wav|bin|wasm)$|"
    r"(?:^|/)(?:package-lock\.json|pnpm-lock\.yaml|yarn\.lock|Cargo\.lock)$|"
    r"(?:scan-secrets|guards)\.py$"
)


def _scan_text(text: str, label: str, out: list[tuple[str, str, str]]) -> None:
    for name, pattern, vgroup in SECRET_RULES:
        for m in pattern.finditer(text):
            val = m.group(vgroup) if vgroup else m.group(0)
            if PLACEHOLDER.search(val):
                continue
            if vgroup and NOT_A_VALUE.search(val):
                continue
            shown = val[:12] + "..." if len(val) > 16 else val
            out.append((label, name, shown))


def scan_secrets(root: pathlib.Path, history: bool = False) -> tuple[bool, list[str]]:
    findings: list[tuple[str, str, str]] = []
    if history:
        rc, out = git_run(root, "rev-list", "--objects", "--all", timeout=60)
        if rc == 0 and out:
            oids = sorted({ln.split()[0] for ln in out.splitlines() if ln.strip()})
            try:
                proc = subprocess.run(
                    ["git", "cat-file", "--batch"],
                    cwd=str(root), input="\n".join(oids),
                    capture_output=True, text=True, errors="replace", timeout=300,
                )
                _scan_text(proc.stdout, "<git-history>", findings)
            except (OSError, subprocess.SubprocessError):
                pass
    else:
        seen: list[str] = []
        for args in (
            ("diff", "--name-only", "--cached"),
            ("diff", "--name-only"),
            ("ls-files", "--others", "--exclude-standard"),
        ):
            rc, out = git_run(root, *args)
            if rc == 0:
                for ln in out.splitlines():
                    rel = ln.strip().replace("\\", "/")
                    if rel and rel not in seen and not SECRET_SKIP_PATH.search(rel):
                        seen.append(rel)
        for rel in seen:
            p = root / rel
            try:
                raw = p.read_bytes()[:2_000_000]
                if b"\x00" in raw[:8000]:
                    continue
                _scan_text(raw.decode("utf-8", errors="replace"), rel, findings)
            except OSError:
                continue

    unique = list(dict.fromkeys(findings))
    if not unique:
        return True, ["secrets: clean"]
    lines = [f"SECRETS DETECTED ({len(unique)}):"]
    for label, name, shown in unique:
        lines.append(f"  {label}: {name} -> {shown}")
    return False, lines


# --- 2. File Caps & Twin Basename Check --------------------------------------

EXEMPT_BASENAMES = {
    "index.ts", "index.tsx", "index.js", "index.mjs", "index.html", "index.md",
    "mod.rs", "main.rs", "lib.rs", "build.rs", "main.py", "__init__.py",
    "README.md", "CHANGELOG.md", "LICENSE", "AGENTS.md", "CLAUDE.md", "SKILL.md",
    "package.json", "tsconfig.json", "build.gradle.kts", "settings.gradle.kts",
    "proguard-rules.pro", "AndroidManifest.xml", "styles.css", "types.ts",
    "schema.ts", "constants.ts", "test_contract.py",
}


def is_twin_exempt(rel: str, patterns: list[str]) -> bool:
    name = pathlib.PurePosixPath(rel).name
    parts = rel.split("/")
    for raw in patterns:
        pat = str(raw).strip().replace("\\", "/")
        if not pat:
            continue
        if pat.endswith("/") and rel.startswith(pat):
            return True
        if "/" not in pat and fnmatch.fnmatchcase(name, pat):
            return True
        if "/" in pat and not pat.endswith("/"):
            segs = pat.split("/")
            if len(segs) == len(parts) and all(fnmatch.fnmatchcase(a, b) for a, b in zip(parts, segs)):
                return True
    return False


def scoped_changes(
    root: pathlib.Path, cfg: dict[str, Any], track: str | None = None, since: str | None = None
) -> tuple[set[str], set[str]]:
    """Returns (touched_paths, newly_created_paths) scoped to this track + shared paths."""
    touched: set[str] = set()
    created: set[str] = set()
    if since:
        rc, diff_out = git_run(root, "diff", "--name-only", f"{since}..HEAD")
        if rc == 0:
            touched.update(ln.strip().replace("\\", "/") for ln in diff_out.splitlines() if ln.strip())
        rc, added_out = git_run(root, "diff", "--name-status", "--diff-filter=A", f"{since}..HEAD")
        if rc == 0:
            for ln in added_out.splitlines():
                parts = ln.split("\t")
                if len(parts) >= 2:
                    created.add(parts[-1].strip().replace("\\", "/"))

    for args in (("diff", "--name-only", "HEAD"), ("diff", "--name-only", "--cached")):
        rc, out = git_run(root, *args)
        if rc == 0:
            touched.update(ln.strip().replace("\\", "/") for ln in out.splitlines() if ln.strip())
    rc, untracked = git_run(root, "ls-files", "--others", "--exclude-standard")
    if rc == 0:
        u_set = {ln.strip().replace("\\", "/") for ln in untracked.splitlines() if ln.strip()}
        touched.update(u_set)
        created.update(u_set)

    if track and is_multi_track(cfg):
        def mine(rel: str) -> bool:
            kind, owner = path_owner(cfg, rel)
            return kind != "track" or owner == track.lower()
        touched = {p for p in touched if mine(p)}
        created = {p for p in created if mine(p)}
    return touched, created


def check_file_caps(
    root: pathlib.Path,
    cfg: dict[str, Any],
    track: str | None = None,
    since: str | None = None,
    all_files: bool = False,
) -> dict[str, Any]:
    caps = cfg.get("file_caps") or {}
    soft = int(caps.get("soft", 500))
    hard = int(caps.get("hard", 800))
    exts = {e if e.startswith(".") else f".{e}" for e in (caps.get("extensions") or [])}
    skips = skip_prefixes(cfg) + [
        (s.rstrip("/") + "/") for s in (caps.get("skip_prefixes") or []) if str(s).strip()
    ]
    exempt_pats = [str(p) for p in (caps.get("twin_exempt") or [])]

    def is_skipped(rel: str) -> bool:
        return any(rel == p.rstrip("/") or rel.startswith(p) for p in skips)

    if all_files:
        rc, ls_out = git_run(root, "ls-files")
        touched = {ln.strip() for ln in ls_out.splitlines() if ln.strip()} if rc == 0 else set()
        created: set[str] = set()
    else:
        touched, created = scoped_changes(root, cfg, track=track, since=since)

    code_files = sorted(
        rel for rel in touched
        if pathlib.PurePosixPath(rel).suffix.lower() in exts
        and not is_skipped(rel)
        and (root / rel).is_file()
    )

    over_hard: list[tuple[str, int]] = []
    over_soft: list[tuple[str, int]] = []
    for rel in code_files:
        try:
            with open(root / rel, "rb") as f:
                lines = sum(1 for _ in f)
            if lines > hard:
                over_hard.append((rel, lines))
            elif lines > soft:
                over_soft.append((rel, lines))
        except OSError:
            continue

    twins: list[tuple[str, str]] = []
    if created:
        rc, all_tracked = git_run(root, "ls-files")
        by_name: dict[str, list[str]] = {}
        if rc == 0:
            for rel in (ln.strip() for ln in all_tracked.splitlines() if ln.strip()):
                if not is_skipped(rel):
                    by_name.setdefault(pathlib.PurePosixPath(rel).name, []).append(rel)
        for rel in sorted(created):
            name = pathlib.PurePosixPath(rel).name
            if (
                name in EXEMPT_BASENAMES
                or pathlib.PurePosixPath(rel).suffix.lower() not in exts
                or is_skipped(rel)
                or is_twin_exempt(rel, exempt_pats)
            ):
                continue
            for other in by_name.get(name, []):
                if other != rel:
                    twins.append((rel, other))

    lines_out: list[str] = []
    if not (over_hard or over_soft or twins):
        lines_out.append(f"file-caps: clean ({len(code_files)} code file(s) checked)")
    for rel, n in over_hard:
        lines_out.append(f"HARD CAP  {n} > {hard}: {rel}")
    for rel, n in over_soft:
        lines_out.append(f"soft cap  {n} > {soft}: {rel} (defer split to Vault)")
    for rel, other in twins:
        lines_out.append(f"twin name {rel} shares basename with {other}")
    return {
        "ok": len(over_hard) == 0,
        "over_hard": over_hard,
        "over_soft": over_soft,
        "twins": twins,
        "lines": lines_out,
    }


# --- 3. Bidirectional Codebase Index Check -----------------------------------

BINARY_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".icns", ".svg",
    ".mp4", ".mov", ".webm", ".mkv", ".mp3", ".wav", ".ogg", ".m4a", ".flac",
    ".zip", ".7z", ".gz", ".tgz", ".tar", ".rar", ".jar", ".apk", ".aab", ".ipa",
    ".dmg", ".msi", ".exe", ".dll", ".so", ".dylib", ".wasm", ".pyc",
    ".woff", ".woff2", ".ttf", ".otf", ".eot", ".pdf", ".db", ".sqlite", ".sqlite3", ".bin",
}

BOOKKEEPING_NAMES = {
    "AGENTS.md", "CLAUDE.md", "GEMINI.md", "DECISIONS.md", "ROADMAP.md",
    "CODEBASE_INDEX.md", ".gitignore", ".mcp.json",
    "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "Cargo.lock",
}

ANCHORED_PATH_RE = re.compile(r"`([^`\n]+)`")
TABLE_ROW_RE = re.compile(r"^\|\s*`([^`]+)`\s*\|")


def check_codebase_index(
    root: pathlib.Path, cfg: dict[str, Any], track: str | None = None, since: str | None = None
) -> tuple[bool, list[str]]:
    if not cfg.get("codebase_index", True):
        return True, ["index: disabled in config"]
    index_path = root / "docs" / "CODEBASE_INDEX.md"
    if not index_path.is_file():
        return True, ["index: no docs/CODEBASE_INDEX.md (skipped)"]

    text = index_path.read_text(encoding="utf-8")
    indexed_paths = {m.strip().replace("\\", "/") for m in ANCHORED_PATH_RE.findall(text)}
    skips = skip_prefixes(cfg)
    extra_sfx = {str(s).lower() for s in (cfg.get("index_skip_suffixes") or [])}

    touched, _ = scoped_changes(root, cfg, track=track, since=since)
    # Also include any paths queued by PostToolUse hook:
    pending_file = local_dir(root) / "pending-index.txt"
    if pending_file.is_file():
        for ln in pending_file.read_text(encoding="utf-8").splitlines():
            p = ln.strip().replace("\\", "/")
            if p:
                if not (track and is_multi_track(cfg)) or path_owner(cfg, p)[1] in ("", track.lower()):
                    touched.add(p)

    missing: list[str] = []
    for rel in sorted(touched):
        name = pathlib.PurePosixPath(rel).name
        sfx = pathlib.PurePosixPath(rel).suffix.lower()
        if name in BOOKKEEPING_NAMES or sfx in (BINARY_SUFFIXES | extra_sfx):
            continue
        if any(rel == p.rstrip("/") or rel.startswith(p) for p in skips):
            continue
        if (root / rel).is_file() and rel not in indexed_paths:
            missing.append(rel)

    phantoms: list[str] = []
    for ln in text.splitlines():
        m = TABLE_ROW_RE.match(ln)
        if not m:
            continue
        rel = m.group(1).strip().replace("\\", "/")
        if track and is_multi_track(cfg):
            kind, owner = path_owner(cfg, rel)
            if kind == "track" and owner != track.lower():
                continue
        if not (root / rel).exists():
            phantoms.append(rel)
    if phantoms:
        # A row for a file git ignores on purpose (one machine's own settings, such as an SDK path)
        # describes something that exists only where it was made: absent here is not deleted.
        # `check-ignore` names only the ignored paths, and never a tracked one that was deleted.
        rc_ig, out_ig = git_run(root, "check-ignore", "--", *phantoms)
        if rc_ig == 0:
            ignored = {ln.strip().replace("\\", "/") for ln in out_ig.splitlines() if ln.strip()}
            phantoms = [p for p in phantoms if p not in ignored]

    if not missing and not phantoms:
        if pending_file.is_file():
            rem = [
                ln.strip() for ln in pending_file.read_text(encoding="utf-8").splitlines()
                if ln.strip() and ln.strip().replace("\\", "/") not in indexed_paths
            ]
            if rem:
                pending_file.write_text("".join(p + "\n" for p in rem), encoding="utf-8", newline="\n")
            else:
                pending_file.unlink(missing_ok=True)
        return True, ["index: clean"]

    out: list[str] = []
    if missing:
        out.append(f"UNINDEXED FILES ({len(missing)}) — add a 1-line row to docs/CODEBASE_INDEX.md:")
        out.extend(f"  + {p}" for p in missing)
    if phantoms:
        out.append(f"PHANTOM INDEX ROWS ({len(phantoms)}) — remove deleted paths from docs/CODEBASE_INDEX.md:")
        out.extend(f"  - {p}" for p in phantoms)
    return False, out


# --- 4. Fingerprinted Build/Check Command Runner -----------------------------

def tree_fingerprint(root: pathlib.Path) -> str:
    sha = head_sha(root)
    _, status = git_run(root, "status", "--porcelain", "-uall")
    h = hashlib.sha1(f"{sha}\n{status}\n".encode("utf-8"))
    for ln in status.splitlines():
        if len(ln) >= 4:
            rel = ln[3:].split(" -> ")[-1].strip().strip('"')
            p = root / rel
            if p.is_file():
                st = p.stat()
                h.update(f"{rel}:{st.st_size}:{st.st_mtime_ns}\n".encode("utf-8"))
    return h.hexdigest()[:16]


def resolve_check_commands(
    root: pathlib.Path, cfg: dict[str, Any], track: str | None = None, since: str | None = None
) -> list[str]:
    repo_cmd = str(cfg.get("check_command") or "").strip()
    if not (track and is_multi_track(cfg)):
        return [repo_cmd] if repo_cmd else []
    t_info = track_map(cfg).get(track.lower(), {})
    cmds: list[str] = []
    if "check_command" in t_info:
        tc = str(t_info.get("check_command") or "").strip()
        if tc:
            cmds.append(tc)
    elif repo_cmd:
        cmds.append(repo_cmd)

    # If shared_paths were modified in this session, also enforce repo-wide check_command:
    touched, _ = scoped_changes(root, cfg, track=track, since=since)
    if repo_cmd and repo_cmd not in cmds:
        if any(path_owner(cfg, p)[0] == "shared" for p in touched):
            cmds.append(repo_cmd)
    return cmds


def run_check_commands(
    root: pathlib.Path, cfg: dict[str, Any], track: str | None = None, since: str | None = None, reuse_receipt: bool = True
) -> tuple[bool, list[str]]:
    cmds = resolve_check_commands(root, cfg, track=track, since=since)
    if not cmds:
        return True, ["check: no check_command configured for this scope"]

    t_key = (track or "main").lower()
    receipt_path = local_dir(root) / f"check-{t_key}.json"
    fp = tree_fingerprint(root)
    if reuse_receipt and receipt_path.is_file():
        try:
            rec = json.loads(receipt_path.read_text(encoding="utf-8"))
            if rec.get("ok") and rec.get("cmds") == cmds and rec.get("fingerprint") == fp:
                return True, [f"check: verified green via receipt ({rec.get('ran_at', '')})"]
        except (OSError, ValueError):
            pass

    notes: list[str] = []
    for cmd in cmds:
        try:
            proc = subprocess.run(
                cmd, cwd=str(root), shell=True, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=600,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return False, [f"check FAILED to execute `{cmd}`: {exc}"]
        if proc.returncode != 0:
            combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip().splitlines()
            tail = "\n".join(f"    {ln}" for ln in combined[-25:])
            receipt_path.write_text(
                json.dumps({"ok": False, "cmds": cmds, "fingerprint": fp, "ran_at": now_iso()}, indent=2) + "\n",
                encoding="utf-8",
            )
            return False, [f"check FAILED (`{cmd}`, exit {proc.returncode}):\n{tail}"]
        notes.append(f"check passed: `{cmd}`")

    receipt_path.write_text(
        json.dumps({"ok": True, "cmds": cmds, "fingerprint": fp, "head": head_sha(root), "ran_at": now_iso()}, indent=2) + "\n",
        encoding="utf-8",
    )
    return True, notes
