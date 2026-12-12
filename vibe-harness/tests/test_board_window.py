#!/usr/bin/env python3
"""
The board in a window of its own (2026-12-12): each promise as a test, with a stand-in for the
browser (no real window is opened here).
  1. The window is the browser's app form, in an instance that is the board's alone, private,
     and told never to sign in or sync (the flags of `headless-edge-scratch-profile-syncs-your-account.md`).
  2. Closing the window stops the helper, by itself and cleanly.
  3. A browser process that ends at once (the board's window was already open, and the new one
     joined it) does NOT stop the helper.
  4. Folded columns and the theme are kept by the helper, since a private window forgets them;
     the page arrives already in the chosen theme. Anything else sent as a setting is dropped.
  5. The icon is a real picture, served to the window and written as an .ico for the shortcut.
"""

from __future__ import annotations

import http.client
import json
import os
import pathlib
import re
import struct
import subprocess
import sys
import tempfile
import time
import unittest

HARNESS_ROOT = pathlib.Path(__file__).resolve().parent.parent
DASH = HARNESS_ROOT / "dashboard"
sys.path.insert(0, str(DASH))
import appwindow  # noqa: E402

STAND_IN_BROWSER = r'''
import json, os, sys, time
open(os.environ["STAND_IN_RECORD"], "w", encoding="utf-8").write(json.dumps(sys.argv[1:]))
time.sleep(float(os.environ.get("STAND_IN_OPEN_FOR", "0")))
'''


class TestTheBoardWindow(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        (base / "projects").mkdir()
        self.root, self.record, self.state = base / "projects", base / "record.json", base / "home" / "running.json"
        stand_in = base / "browser.py"
        stand_in.write_text(STAND_IN_BROWSER, encoding="utf-8")
        self.env = {**os.environ, "VIBE_BOARD_STATE": str(self.state), "STAND_IN_RECORD": str(self.record),
                    "VIBE_BOARD_BROWSER": json.dumps([sys.executable, str(stand_in)])}
        self.proc: subprocess.Popen | None = None

    def tearDown(self) -> None:
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.kill()
            self.proc.stdout.close()
        self.tmp.cleanup()

    def start(self, open_for: str, *extra: str) -> int:
        self.proc = subprocess.Popen(
            [sys.executable, str(DASH / "serve.py"), "--port", "0", "--root", str(self.root), *extra],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", env={**self.env, "STAND_IN_OPEN_FOR": open_for},
        )
        return int(re.search(r":(\d+)/", self.proc.stdout.readline()).group(1))

    def test_1_and_2_the_window_is_private_and_closing_it_stops_the_helper(self) -> None:
        port = self.start("7", "--open")
        for _ in range(50):
            if self.record.is_file():
                break
            time.sleep(0.1)
        args = json.loads(self.record.read_text(encoding="utf-8"))
        self.assertEqual(args[0], f"--app=http://127.0.0.1:{port}/")
        self.assertEqual(args[1], f"--user-data-dir={self.state.parent / 'board-window'}")
        for flag in ("--inprivate", "--no-first-run", "--disable-sync", "--disable-extensions", "--disable-background-mode",
                     "--disable-features=msImplicitSignin,msEdgeImplicitSignIn"):
            self.assertIn(flag, args)
        self.assertIsNone(self.proc.poll())  # the window is open: the helper is up
        self.assertEqual(self.proc.wait(timeout=20), 0)  # the window closed (the stand-in ended): the helper stopped by itself
        self.assertFalse(self.state.exists())

    def test_3_a_window_that_joined_one_already_open_does_not_stop_the_helper(self) -> None:
        self.start("0", "--open")
        time.sleep(7)  # well past the moment the stand-in ended
        self.assertIsNone(self.proc.poll())
        rc = subprocess.run([sys.executable, str(DASH / "serve.py"), "--stop"], env=self.env, capture_output=True, text=True, timeout=20)
        self.assertIn("board: stopped", rc.stdout)
        self.assertEqual(self.proc.wait(timeout=15), 0)

    def test_4_and_5_settings_are_kept_by_the_helper_and_the_icon_is_a_picture(self) -> None:
        port = self.start("0")
        host = f"127.0.0.1:{port}"
        token = json.loads(self.state.read_text(encoding="utf-8"))["token"]

        def send(method: str, path: str, body: object = None) -> tuple[int, dict, bytes]:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
            headers = {"Host": host, "Origin": f"http://{host}", "Content-Type": "application/json", "X-Board-Token": token} if body is not None else {"Host": host}
            conn.request(method, path, body=None if body is None else json.dumps(body).encode(), headers=headers)
            res = conn.getresponse()
            out = res.status, {k.lower(): v for k, v in res.getheaders()}, res.read()
            conn.close()
            return out

        self.assertEqual(send("POST", "/api/ui", {"ui": {"folded": ["now", "done"], "seen": ["now"], "theme": "light", "token": "x", "junk": {"a": 1}}})[0], 200)
        kept = json.loads((self.state.parent / "board-ui.json").read_text(encoding="utf-8"))
        self.assertEqual(kept, {"folded": ["now", "done"], "seen": ["now"], "theme": "light"})
        status, headers, page = send("GET", "/")
        text = page.decode("utf-8")
        self.assertIn('<html lang="en" data-theme="light">', text)  # in the chosen theme before the first paint
        self.assertIn('<link rel="icon" href="/favicon.png">', text)
        self.assertIn("img-src 'self' data:", headers["content-security-policy"])
        live = json.loads(re.search(r'id="board-data"[^>]*>(.*?)</script>', text, re.S).group(1))["live"]
        self.assertEqual(live["ui"], kept)
        self.assertEqual(send("POST", "/api/ui", {"ui": {"theme": "pink"}})[0], 200)
        self.assertEqual(json.loads((self.state.parent / "board-ui.json").read_text(encoding="utf-8")), {})  # not a theme: not kept

        status, headers, png = send("GET", "/favicon.png")
        self.assertEqual((status, headers["content-type"], png[:8]), (200, "image/png", b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(struct.unpack(">II", png[16:24]), (64, 64))
        ico = appwindow.write_icon(pathlib.Path(self.tmp.name) / "board.ico").read_bytes()
        self.assertEqual(struct.unpack("<HHH", ico[:6]), (0, 1, 1))
        self.assertEqual(ico[22:30], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", ico[22 + 16:22 + 24]), (256, 256))


if __name__ == "__main__":
    unittest.main(verbosity=2)
