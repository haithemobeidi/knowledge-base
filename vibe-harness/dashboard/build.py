#!/usr/bin/env python3
"""
build.py: the board as ONE self-contained HTML file (data, styles and scripts inlined).

The output holds every project's real work and the Knowledge Base is public, so the page
may only be written where git cannot pick it up: outside every repository, or at a path the
repository ignores. The default is `board.html` at the Knowledge Base root (the founder,
2026-12-12: "move the board to the kb folder"), which `.gitignore` names; the build stops
if that is ever not so. Nothing here writes into a project.

Usage:
  python build.py                      # snapshot every project, write <Knowledge Base>/board.html
  python build.py --out <file.html>    # somewhere else
  python build.py --snapshot <s.json>  # build from a saved snapshot instead of reading projects

The file this writes is a SNAPSHOT: read-only, true as of the moment it was built. The live
board, where changes can be made, is the same page served by `serve.py` (start it with the
`Board` launcher in the Knowledge Base folder).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
PAGE = HERE / "page"
sys.path.insert(0, str(HERE))
import snapshot as snap_mod  # noqa: E402

JS_ORDER = ["model.js", "flip.js", "render.js", "detail.js", "actions.js", "buddy.js", "main.js"]
DEFAULT_OUT = snap_mod.KB_ROOT / "board.html"
COLOUR_SLOTS = 3  # the most project colours that stay distinguishable side by side (dataviz validator)


def assign_colours(projects: list[dict]) -> None:
    """The busiest projects get the three colours; every other project a neutral dot (slot 0)."""
    ranked = sorted((p for p in projects if p.get("commits_30d", 0) > 0), key=lambda p: -p["commits_30d"])
    slots = {p["name"]: i + 1 for i, p in enumerate(ranked[:COLOUR_SLOTS])}
    for p in projects:
        p["slot"] = slots.get(p["name"], 0)


def build(snap: dict, live: dict | None = None, nonce: str = "") -> str:
    """The page as one string. `live` (the helper's token) makes it the live board; without it
    the page is a read-only snapshot. `nonce` marks the page's own inline style and scripts,
    so the helper's content policy can refuse any other."""
    assign_colours(snap["projects"])
    snap = {**snap, "live": live}
    html = (PAGE / "board.html").read_text(encoding="utf-8")
    if live:  # served by the helper: its icon, and the theme the reader chose, there before the first paint
        html = html.replace("<title>Board</title>", '<title>Board</title>\n<link rel="icon" href="/favicon.png">')
        theme = (live.get("ui") or {}).get("theme")
        if theme in ("light", "dark"):
            html = html.replace('<html lang="en">', f'<html lang="en" data-theme="{theme}">')
    if nonce:  # on the template, before any project text is in the page
        html = html.replace("<script>", f'<script nonce="{nonce}">').replace("<style>", f'<style nonce="{nonce}">')
    css = (PAGE / "board.css").read_text(encoding="utf-8")
    # Each file in its own scope: they share only window.B, never a top-level name.
    js = "\n".join(f"/* {f} */\n(() => {{\n{(PAGE / f).read_text(encoding='utf-8')}\n}})();" for f in JS_ORDER)
    # "<" only ever appears inside JSON strings, so < keeps a "</script>" in any item harmless.
    data = json.dumps(snap, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    for marker, value in (("/*__CSS__*/", css), ("/*__JS__*/", js), ("__DATA__", data)):
        if html.count(marker) != 1:
            raise SystemExit(f"build: the page template must hold {marker} exactly once")
        html = html.replace(marker, value)
    return html


def refuse_committable(out: pathlib.Path) -> None:
    """Stop before writing the page anywhere a commit could carry it.

    Inside a repository the path must be one git ignores (a tracked file never counts as
    ignored), so the page cannot ride `git add` into a public repo. Outside every repository
    there is nothing to check.
    """
    rc, top = snap_mod.git_run(out.parent, "rev-parse", "--show-toplevel")
    if rc != 0 or not top.strip():
        return
    rc, _ = snap_mod.git_run(out.parent, "check-ignore", "-q", "--", str(out))
    if rc != 0:
        raise SystemExit(
            f"build: refusing to write {out}\n"
            f"  It is inside the repository {top.strip()} and git does not ignore it, so a commit could\n"
            "  publish every project's items. Add the path to that repository's .gitignore, or pass --out\n"
            "  a path outside every repository."
        )


def main() -> None:
    snap_mod.configure_utf8()
    ap = argparse.ArgumentParser(description="Build the board as one self-contained HTML file")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--root", default=str(snap_mod.KB_ROOT.parent), help="folder that holds the project checkouts")
    ap.add_argument("--snapshot", help="build from this saved snapshot JSON")
    a = ap.parse_args()
    snap = (
        json.loads(pathlib.Path(a.snapshot).read_text(encoding="utf-8"))
        if a.snapshot
        else snap_mod.snapshot(pathlib.Path(a.root))
    )
    out = pathlib.Path(a.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    refuse_committable(out)
    out.write_text(build(snap), encoding="utf-8", newline="\n")
    items = sum(len(p["items"]) for p in snap["projects"])
    print(f"board: {out} ({out.stat().st_size:,} bytes; {len(snap['projects'])} projects, {items} items)")
    for e in snap.get("errors", []):
        print(f"  could not read {e['project']}: {e['error']}")


if __name__ == "__main__":
    main()
