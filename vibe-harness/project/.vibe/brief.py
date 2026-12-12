#!/usr/bin/env python3
"""
brief.py — Renders the compact Baton startup & compaction brief for vibe-harness.
"""

from __future__ import annotations

import pathlib
from typing import Any

from board_outbox import applied_block, picked_block
from vault_ops import vault_count_line
from core import (
    discover_versions,
    git_run,
    head_sha,
    is_multi_track,
    path_owner,
    read_baton,
    read_jsonl,
    track_map,
    unwrapped_commits,
)


def sync_line(root: pathlib.Path, sync: dict[str, Any], auto_pull: bool = True) -> tuple[str, str | None]:
    pulled_note = ""
    if sync["behind"] > 0:
        if sync["ahead"] > 0:
            return (
                f"diverged (+{sync['ahead']} / -{sync['behind']})",
                f"🚨 Branch has DIVERGED ({sync['ahead']} ahead, {sync['behind']} behind origin). Stop and ask the user.",
            )
        if sync["dirty"]:
            return (
                f"behind by {sync['behind']} with dirty tree",
                f"🚨 Checkout is {sync['behind']} commit(s) behind origin AND has uncommitted changes. Stop and surface both.",
            )
        if auto_pull:
            rc, _ = git_run(root, "pull", "--ff-only", timeout=25)
            if rc == 0:
                pulled_note = f" (auto-pulled {sync['behind']} commit(s))"
                sync["head_short"] = head_sha(root, short=True)
                sync["behind"] = 0
            else:
                return ("pull failed", "🚨 `git pull --ff-only` failed. Surface to user before reading state.")
    sha = sync.get("head_short") or "uncommitted"
    net = "" if sync.get("fetch_ok") else " (offline — remote currency unverified)"
    ahead = f", ahead {sync['ahead']}" if sync.get("ahead") else ""
    return f"synced @ `{sha}`{ahead}{pulled_note}{net}", None


def partition_dirty(cfg: dict[str, Any], dirty: list[str], track: str) -> tuple[list[str], int]:
    if not is_multi_track(cfg):
        return dirty, 0
    mine: list[str] = []
    others = 0
    for p in dirty:
        kind, owner = path_owner(cfg, p)
        if kind == "track" and owner != track.lower():
            others += 1
        else:
            mine.append(p)
    return mine, others


def render_baton_brief(
    root: pathlib.Path, cfg: dict[str, Any], track: str, sync_text: str, dirty: list[str], compact: bool = False,
    applied: list[str] | None = None,
) -> str:
    baton = read_baton(root, track)
    vault = read_jsonl(root / ".vibe" / "vault.jsonl")
    unwrapped = unwrapped_commits(root, cfg, track, baton)
    mine_dirty, other_dirty = partition_dirty(cfg, dirty, track)
    versions = discover_versions(root, cfg, track)
    out: list[str] = []

    if unwrapped:
        out.append(
            f"🚨 **UNWRAPPED WORK DETECTED ON `{track}` ({len(unwrapped)} commit(s) landed AFTER this baton was saved):**"
        )
        out.extend(f"  - `{c}`" for c in unwrapped[:8])
        out.append(
            "👉 Last session closed without updating its Baton. Inspect `git show` on those commits BEFORE trusting `Next Step`!\n"
        )

    # What the user did on the board comes before everything the last session wrote.
    out.extend(applied_block(applied or []))
    out.extend(picked_block(track, baton, vault))

    pings = baton.get("pings") or []
    if pings:
        out.append(f"📬 **CROSS-TRACK INBOX ({len(pings)} ping(s) waiting for `{track}`):**")
        for pg in pings:
            out.append(f"  - [from {pg.get('from', '?')}, {pg.get('date', '')}] {pg.get('message', '')}")
        out.append(f"_(Once handled or deferred, clear with `python .vibe/vibe.py save --track {track} --ack-pings`.)_\n")

    out.append(f"## 🔄 Compacted Context Restored — `{track}`" if compact else f"## 🎯 Active Baton — `{track}`")
    ver_str = (" | " + ", ".join(f"`{v}`" for v in versions)) if versions else ""
    out.append(f"- **Sync & Versions:** {sync_text}{ver_str}")

    dirty_desc = ", ".join(f"`{p}`" for p in mine_dirty[:8]) if mine_dirty else "clean"
    if len(mine_dirty) > 8:
        dirty_desc += f" (+{len(mine_dirty) - 8} more)"
    if other_dirty:
        dirty_desc += f" _({other_dirty} file(s) in other tracks ignored)_"
    out.append(f"- **Working Tree:** {dirty_desc}")

    goal = baton.get("active_goal") or "(No active thread — run `python .vibe/vibe.py list` to pick from Vault)"
    out.append(f"- **Active Thread:** {goal}")
    for idx, bullet in enumerate(baton.get("ephemeral_context") or []):
        if idx == 0:
            out.append("- **Working Context (temporary, not yet in permanent docs):**")
        out.append(f"  - {bullet}")
    if baton.get("status"):
        out.append(f"- **Status:** {baton['status']}")
    if baton.get("last_did"):
        out.append(f"- **Last Verified:** {baton['last_did']}")
    out.append(f"- **Next Step:** {baton.get('next_step') or '(Not set)'}")
    if baton.get("if_fails"):
        out.append(f"- **If It Fails:** {baton['if_fails']}")
    if baton.get("confirm"):
        out.append(f"- **Confirm:** {baton['confirm']}")
    if baton.get("active_files"):
        out.append("- **Active Files:** " + ", ".join(f"`{f}`" for f in baton["active_files"]))

    tdoc = str(baton.get("thread_doc") or "").strip()
    if tdoc:
        tdoc_path = root / tdoc
        if tdoc_path.is_file():
            raw_doc = tdoc_path.read_text(encoding="utf-8", errors="replace").strip()
            snippet = raw_doc[:4000]
            more = f"\n_(Truncated at 4,000 chars — read `{tdoc}` for full spec.)_" if len(raw_doc) > 4000 else ""
            out.append(f"\n### 📄 Thread Spec (`{tdoc}`)\n{snippet}{more}")
        else:
            out.append(f"- **Thread Spec:** `{tdoc}` _(file not found)_")

    counts = vault_count_line(vault, track if is_multi_track(cfg) else None)
    if counts:
        out.append(
            f"- **Vault:** {counts} _(titles: `python .vibe/vibe.py list`; one item whole: `python .vibe/vibe.py show <ID>`)_"
        )

    # A track's own standing rules load only in that track's sessions, whole,
    # and come back after a compaction with the rest of the baton.
    rules_rel = str(track_map(cfg).get(track.lower(), {}).get("rules") or "").strip()
    if rules_rel:
        rules_path = root / rules_rel
        if rules_path.is_file():
            out.append(f"\n### 📘 Track Rules (`{rules_rel}`)\n{rules_path.read_text(encoding='utf-8', errors='replace').strip()}")
        else:
            out.append(f"- **Track Rules:** `{rules_rel}` _(file not found)_")

    blocker_ids = {str(b).upper() for b in (baton.get("blockers") or [])}
    if blocker_ids:
        active_blockers = [v for v in vault if str(v.get("id", "")).upper() in blocker_ids and v.get("status") != "done"]
        if active_blockers:
            out.append("- **Explicit Blockers on This Thread:**")
            out.extend(f"  - `{b['id']}` ({b.get('kind', 'task')}): {b.get('title', '')}" for b in active_blockers)

    if not compact:
        out.append(
            "\n**Start Action:** Give a 3-line read-back (1: active thread + key context, and anything the user picked or changed "
            "on the board, 2: the exact next move in your own words, "
            "the Confirm item restated, and what would make it wrong, 3: sync/tree health) and wait for confirmation if anything is "
            "ambiguous. Save Baton at every Pause-Point commit "
            f"(`python .vibe/vibe.py save --track {track} ...`); send side-thoughts to Vault (`python .vibe/vibe.py defer ...`)."
        )
    return "\n".join(out) + "\n"
