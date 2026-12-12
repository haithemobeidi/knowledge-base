#!/usr/bin/env python3
"""
Questions about the board (2026-12-12): each promise as a test, with a stand-in for Claude Code
(the real program is never started here).
  1. The question travels on stdin and never in the command line; every argument is a fixed
     word; the run has read-only tools, no connectors, and the briefing folder as its only
     working directory; a session's own environment markers are not passed on.
  2. Sonnet at most: a bigger model asked for through the environment is ignored.
  3. A follow-up resumes the conversation only with a well-formed session id.
  4. The briefing holds what the board shows (each item whole, each track's next step) and
     drops a project that left the board.
  5. A run that fails, or no Claude Code at all, comes back as a plain sentence.
  6. Through the helper: the same guards as every other request, and the answer comes back;
     the briefing is written in a folder of its own for that helper's projects, so two boards
     on one machine never answer from each other's files.
"""

from __future__ import annotations

import http.client
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

HARNESS_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HARNESS_ROOT / "dashboard"))
import ask  # noqa: E402

STAND_IN = r'''
import json, os, sys
record = {"argv": sys.argv[1:], "stdin": sys.stdin.read(), "cwd": os.getcwd(), "marks": sorted(k for k in os.environ if k.startswith("CLAUDE"))}
open(os.environ["STAND_IN_RECORD"], "w", encoding="utf-8").write(json.dumps(record))
if os.environ.get("STAND_IN_FAIL"):
    sys.stderr.write("not logged in")
    sys.exit(1)
print(json.dumps({"type": "result", "subtype": "success", "result": "One match:\n[[Solo:V-1]] Crash on save", "session_id": "0f0f0f0f-1111-2222-3333-444444444444"}))
'''
SNAP = {"projects": [
    {"name": "Solo", "can_act": True, "now": [{"track": "main", "next_step": "Build the settings screen", "picks": ["V-1"]}],
     "items": [{"id": "V-1", "kind": "bug", "status": "open", "tracks": ["main"], "title": "Crash on\nsave", "body": "Seen twice on Windows.",
                "until": "", "created": "2026-12-01", "updated": "2026-12-02", "resolution": "", "picked": ["main"], "waiting": ["r1"]}]},
    {"name": "Old Ledger!", "can_act": False, "now": [], "items": [
        {"id": "L-2", "kind": "task", "status": "parked", "tracks": [], "title": "Later thing", "body": "", "until": "the launch",
         "created": "", "updated": "", "resolution": "", "picked": [], "waiting": []}]},
]}


class TestAskTheBoard(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        self.folder = base / "brief"
        self.record = base / "record.json"
        stand_in = base / "stand_in.py"
        stand_in.write_text(STAND_IN, encoding="utf-8")
        self.cmd = json.dumps([sys.executable, str(stand_in)])
        self.keep = dict(os.environ)
        os.environ.update(VIBE_BOARD_ASK_CMD=self.cmd, STAND_IN_RECORD=str(self.record), CLAUDECODE="1", CLAUDE_CODE_SESSION_ID="abc")
        for k in ("VIBE_BOARD_MODEL", "STAND_IN_FAIL"):
            os.environ.pop(k, None)

    def tearDown(self) -> None:
        os.environ.clear()
        os.environ.update(self.keep)
        self.tmp.cleanup()

    def seen(self) -> dict:
        return json.loads(self.record.read_text(encoding="utf-8"))

    def test_1_the_question_is_data_and_the_run_is_read_only(self) -> None:
        nasty = 'homepage tasks"; rm -rf / && echo `whoami` | --dangerously-skip-permissions'
        r = ask.ask(SNAP, nasty, folder=self.folder)
        self.assertEqual(r, {"answer": "One match:\n[[Solo:V-1]] Crash on save", "session": "0f0f0f0f-1111-2222-3333-444444444444", "model": "sonnet"})
        s = self.seen()
        self.assertEqual(s["argv"], [
            "-p", "--model", "sonnet", "--output-format", "json", "--tools", "Read,Grep,Glob", "--disallowedTools", "mcp__*",
            "--permission-mode", "dontAsk", "--strict-mcp-config", "--mcp-config", str(self.folder / "no-mcp.json"), "--max-turns", "10",
        ])
        self.assertFalse(any("rm -rf" in a or "homepage" in a for a in s["argv"]))
        self.assertIn("The owner asks: " + nasty, s["stdin"])
        self.assertIn("Solo | V-1 | bug | open | main | picked first for main, board change not applied yet | Crash on save", s["stdin"])
        self.assertIn("Solo | main | next step: Build the settings screen | picked first: V-1", s["stdin"])
        self.assertIn("You are the board's assistant", s["stdin"])
        self.assertEqual(pathlib.Path(s["cwd"]).resolve(), self.folder.resolve())
        self.assertEqual([m for m in s["marks"] if m in ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID")], [])  # not passed on

    def test_2_sonnet_at_most(self) -> None:
        for asked, used in (("opus", "sonnet"), ("fable", "sonnet"), ("claude-opus-5-5", "sonnet"), ("haiku", "haiku"), ("", "sonnet")):
            os.environ["VIBE_BOARD_MODEL"] = asked
            self.assertEqual(ask.ask(SNAP, "anything", folder=self.folder)["model"], used, asked)
            self.assertEqual(self.seen()["argv"][2], used, asked)

    def test_3_a_follow_up_resumes_only_a_well_formed_session(self) -> None:
        ask.ask(SNAP, "and the bugs?", session="0f0f0f0f-1111-2222-3333-444444444444", folder=self.folder)
        s = self.seen()
        self.assertEqual(s["argv"][-2:], ["--resume", "0f0f0f0f-1111-2222-3333-444444444444"])
        self.assertNotIn("Solo | V-1", s["stdin"])  # the index went with the first question
        self.assertIn("The owner asks: and the bugs?", s["stdin"])
        ask.ask(SNAP, "and the bugs?", session="x; rm -rf /", folder=self.folder)
        self.assertNotIn("--resume", self.seen()["argv"])

    def test_4_the_briefing_is_what_the_board_shows(self) -> None:
        self.folder.mkdir(parents=True)
        (self.folder / "Gone.md").write_text("# a project no longer on the board", encoding="utf-8")
        ask.ask(SNAP, "anything", folder=self.folder)
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), ["CLAUDE.md", "INDEX.md", "Old-Ledger.md", "Solo.md", "no-mcp.json"])
        solo = (self.folder / "Solo.md").read_text(encoding="utf-8")
        self.assertIn("## V-1 [bug, open] Crash on save", solo)
        self.assertIn("Seen twice on Windows.", solo)
        self.assertIn("Next step: Build the settings screen", solo)
        self.assertIn("L-2 | task | parked until the launch", (self.folder / "INDEX.md").read_text(encoding="utf-8"))

    def test_5_a_failure_is_a_plain_sentence(self) -> None:
        os.environ["STAND_IN_FAIL"] = "1"
        self.assertEqual(ask.ask(SNAP, "anything", folder=self.folder), {"error": "Claude Code did not answer: not logged in."})
        self.assertEqual(ask.ask(SNAP, "   ", folder=self.folder), {"error": "Ask something first."})
        real = ask.claude_cmd
        try:
            ask.claude_cmd = lambda: None
            self.assertIn("was not found on this computer", ask.ask(SNAP, "anything", folder=self.folder)["error"])
        finally:
            ask.claude_cmd = real

    def test_6_through_the_helper(self) -> None:
        root = pathlib.Path(self.tmp.name) / "projects"
        root.mkdir()
        env = {**os.environ, "VIBE_BOARD_ASK_DIR": str(self.folder)}
        proc = subprocess.Popen([sys.executable, str(HARNESS_ROOT / "dashboard" / "serve.py"), "--port", "0", "--root", str(root)],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", env=env)
        try:
            port = int(re.search(r":(\d+)/", proc.stdout.readline()).group(1))
            host = f"127.0.0.1:{port}"

            def send(method: str, path: str, body: object = None, **headers: str) -> tuple[int, str]:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
                conn.request(method, path, body=None if body is None else json.dumps(body).encode(), headers={"Host": host, **headers})
                res = conn.getresponse()
                out = res.status, res.read().decode("utf-8")
                conn.close()
                return out

            page = send("GET", "/")[1]
            live = json.loads(re.search(r'id="board-data"[^>]*>(.*?)</script>', page, re.S).group(1))["live"]
            self.assertTrue(live["ask"])
            good = {"Origin": f"http://{host}", "Content-Type": "application/json", "X-Board-Token": live["token"]}
            self.assertEqual(send("POST", "/api/ask", {"question": "hi"}, **{**good, "X-Board-Token": "guess"})[0], 403)
            self.assertEqual(send("POST", "/api/ask", {"question": "hi"}, **{**good, "Origin": "https://evil.example"})[0], 403)
            status, text = send("POST", "/api/ask", {"question": "find homepage tasks"}, **good)
            self.assertEqual(status, 200, text)
            self.assertEqual(json.loads(text)["answer"], "One match:\n[[Solo:V-1]] Crash on save")
            self.assertIn("The owner asks: find homepage tasks", self.seen()["stdin"])
            own = ask.brief_dir(root)
            self.assertEqual(pathlib.Path(self.seen()["cwd"]).resolve(), (self.folder / own.name).resolve())
            self.assertNotEqual(own.name, ask.brief_dir(root.parent).name)  # another projects folder, another briefing
            self.assertEqual([p.name for p in self.folder.iterdir()], [own.name])  # nothing written beside it
            self.assertEqual(send("POST", "/api/ask", {"question": ""}, **good), (400, '{"error": "Ask something first."}'))
        finally:
            proc.terminate()
            proc.wait(timeout=10)
            proc.stdout.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
