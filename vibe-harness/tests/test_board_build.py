#!/usr/bin/env python3
"""
The board's page holds every project's real items, and the Knowledge Base is public
(2026-12-12): the build may only write it where a commit cannot carry it.
  1. Inside a repository, at a path git does not ignore: refused, and nothing is written.
  2. Inside a repository, at a path its .gitignore names: built.
  3. Over a file the repository already tracks: refused (a tracked file is never "ignored"),
     and the file keeps its content.
  4. Outside every repository: built.
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

HARNESS_ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILD_PY = HARNESS_ROOT / "dashboard" / "build.py"


def run(cwd: pathlib.Path, *args: str) -> tuple[int, str]:
    p = subprocess.run(list(args), cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    return p.returncode, p.stdout + p.stderr


class TestBoardBuildNeverLeaks(unittest.TestCase):
    def test_page_is_written_only_where_git_cannot_pick_it_up(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            snap = base / "snap.json"
            snap.write_text(json.dumps({"built": "2026-12-12T12:00:00+00:00", "projects": [], "errors": []}), encoding="utf-8")
            repo = base / "repo"
            repo.mkdir()
            run(repo, "git", "init", "-b", "main")
            run(repo, "git", "config", "user.email", "t@t.c")
            run(repo, "git", "config", "user.name", "T")
            (repo / ".gitignore").write_text("/board.html\n", encoding="utf-8")
            (repo / "site.html").write_text("the public site\n", encoding="utf-8")
            run(repo, "git", "add", ".")
            run(repo, "git", "commit", "-m", "init")
            build = [sys.executable, str(BUILD_PY), "--snapshot", str(snap), "--out"]

            # 1. Not ignored: refused, nothing written.
            rc, out = run(base, *build, str(repo / "leak.html"))
            self.assertNotEqual(rc, 0, out)
            self.assertIn("refusing to write", out)
            self.assertFalse((repo / "leak.html").exists())

            # 2. Ignored: built, and git still sees a clean tree.
            rc, out = run(base, *build, str(repo / "board.html"))
            self.assertEqual(rc, 0, out)
            self.assertIn("<title>Board</title>", (repo / "board.html").read_text(encoding="utf-8"))
            _, status = run(repo, "git", "status", "--porcelain")
            self.assertEqual(status.strip(), "")

            # 3. A tracked file: refused, content untouched.
            rc, out = run(base, *build, str(repo / "site.html"))
            self.assertNotEqual(rc, 0, out)
            self.assertEqual((repo / "site.html").read_text(encoding="utf-8"), "the public site\n")

            # 4. Outside every repository: built.
            rc, out = run(base, *build, str(base / "elsewhere" / "board.html"))
            self.assertEqual(rc, 0, out)
            self.assertTrue((base / "elsewhere" / "board.html").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
