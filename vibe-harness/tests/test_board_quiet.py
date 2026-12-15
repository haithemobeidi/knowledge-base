#!/usr/bin/env python3
"""
The helper never opens a terminal (2026-12-12, after its first real launch opened one for every
git command, about 45 per read, a read a minute): each promise as a test.
  1. A git command started by the engine has no window of its own.
  2. Inside the helper, EVERY program it starts is forced to have no window, also one whose
     call forgot to ask for that.
  3. A second read of the projects inside five minutes starts no program at all.
  4. The helper can be stopped: by the page (`/api/quit`, behind the same guards as a change)
     and by `serve.py --stop`, which finds it through its state file.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

HARNESS_ROOT = pathlib.Path(__file__).resolve().parent.parent
DASH = HARNESS_ROOT / "dashboard"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

INSIDE_THE_HELPER = r'''
import json, pathlib, subprocess, sys
sys.path.insert(0, sys.argv[1])
import serve  # the helper's own module: importing it is what a launch does first
seen = []
# Spy under the helper's wrapper on Windows; elsewhere there is no wrapper (no window to hide), so on Popen itself.
base = subprocess.Popen.__mro__[1] if subprocess.Popen.__name__ == "_QuietPopen" else subprocess.Popen
real_init = base.__init__
def spy(self, *a, **kw):
    seen.append(kw.get("creationflags", 0))
    real_init(self, *a, **kw)
base.__init__ = spy
subprocess.run([sys.executable, "-c", "pass"])                      # a call that asked for nothing
subprocess.run(["git", "--version"], capture_output=True)           # another
flags_plain = list(seen)
board = serve.Board(pathlib.Path(sys.argv[2]), 0)
seen.clear(); board.read_all(); first = len(seen); first_flags = list(seen)
seen.clear(); board.read_all(); second = len(seen)
print(json.dumps({"wrapper": subprocess.Popen.__name__, "plain": flags_plain, "first": first, "first_flags": first_flags, "second": second}))
'''


def run(cwd: pathlib.Path, *args: str, env: dict | None = None) -> tuple[int, str]:
    p = subprocess.run(list(args), cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, env=env)
    return p.returncode, p.stdout + p.stderr


def make_projects(base: pathlib.Path) -> pathlib.Path:
    root = base / "projects"
    repo = root / "Demo"
    repo.mkdir(parents=True)
    run(repo, "git", "init", "-b", "main")
    run(repo, "git", "config", "user.email", "t@t.c")
    run(repo, "git", "config", "user.name", "T")
    rc, out = run(HARNESS_ROOT, sys.executable, str(HARNESS_ROOT / "install.py"), "--project", str(repo), "--name", "Demo")
    assert rc == 0, out
    run(repo, "git", "add", "-A")
    run(repo, "git", "commit", "-m", "Session: seed")
    return root


class TestTheHelperIsQuiet(unittest.TestCase):
    def test_1_a_git_command_has_no_window(self) -> None:
        sys.path.insert(0, str(HARNESS_ROOT / "project" / ".vibe"))
        import core
        seen: dict = {}
        real = core.subprocess.run
        try:
            core.subprocess.run = lambda *a, **kw: (seen.update(kw), real(*a, **kw))[1]
            core.git_run(HARNESS_ROOT, "--version")
        finally:
            core.subprocess.run = real
        self.assertEqual(seen.get("creationflags"), NO_WINDOW)
        if os.name == "nt":
            self.assertNotEqual(NO_WINDOW, 0)

    def test_2_and_3_everything_the_helper_starts_is_windowless_and_a_second_read_starts_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_projects(pathlib.Path(tmp))
            script = pathlib.Path(tmp) / "inside.py"
            script.write_text(INSIDE_THE_HELPER, encoding="utf-8")
            rc, out = run(HARNESS_ROOT, sys.executable, str(script), str(DASH), str(root))
            self.assertEqual(rc, 0, out)
            r = json.loads(out.strip().splitlines()[-1])
            if os.name == "nt":
                self.assertEqual(r["wrapper"], "_QuietPopen")
                self.assertEqual(len(r["plain"]), 2)
                for flags in r["plain"] + r["first_flags"]:  # also the calls that never asked
                    self.assertTrue(flags & NO_WINDOW, r)
            self.assertGreater(r["first"], 0)  # the first read does ask git (activity; the KB's own notes)
            self.assertEqual(r["second"], 0, r)  # the next one, a moment later, starts nothing

    def test_4_the_helper_can_be_stopped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_projects(pathlib.Path(tmp))
            state = pathlib.Path(tmp) / "running.json"
            env = {**os.environ, "VIBE_BOARD_STATE": str(state)}
            serve = [sys.executable, str(DASH / "serve.py")]
            for how in ("page", "command"):
                proc = subprocess.Popen([*serve, "--port", "0", "--root", str(root)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        text=True, encoding="utf-8", env=env)
                try:
                    port = int(re.search(r":(\d+)/", proc.stdout.readline()).group(1))
                    self.assertEqual(json.loads(state.read_text(encoding="utf-8"))["port"], port)
                    if how == "page":
                        import http.client
                        host, token = f"127.0.0.1:{port}", json.loads(state.read_text(encoding="utf-8"))["token"]
                        good = {"Host": host, "Origin": f"http://{host}", "Content-Type": "application/json", "X-Board-Token": token}

                        def quit_with(headers: dict) -> int:
                            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                            conn.request("POST", "/api/quit", body=b"{}", headers=headers)
                            status = conn.getresponse().status
                            conn.close()
                            return status

                        self.assertEqual(quit_with({**good, "X-Board-Token": "guess"}), 403)  # not anybody's to stop
                        self.assertEqual(quit_with({**good, "Origin": "https://evil.example"}), 403)
                        self.assertIsNone(proc.poll())
                        self.assertEqual(quit_with(good), 200)
                    else:
                        rc, out = run(HARNESS_ROOT, *serve, "--stop", env=env)
                        self.assertIn("board: stopped", out)
                    self.assertEqual(proc.wait(timeout=15), 0)  # it ended by itself, cleanly
                    self.assertFalse(state.exists())
                finally:
                    if proc.poll() is None:
                        proc.kill()
                    proc.stdout.close()
            rc, out = run(HARNESS_ROOT, *serve, "--stop", env=env)
            self.assertIn("no helper is running", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
