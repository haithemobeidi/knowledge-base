#!/usr/bin/env python3
"""
The board's helper (2026-12-12): each promise as a test, against a real helper process.
  1. The page it serves is the live board: it carries the launch secret, and a content policy
     that lets only the page's own script and style run.
  2. Only its own address and its own page may talk to it: a foreign Host, a foreign Origin,
     a missing or wrong secret and a non-JSON body are each refused, and nothing is written.
  3. A change is checked before it is accepted (unknown project, a path for a project, an
     unknown change, an item that is not there, the same close twice).
  4. An accepted change is one file in the project's outbox, outside git; the project's
     tracked files are untouched, and the board shows the item as it will be, marked waiting.
  5. Undo takes it back; a second undo says it is gone.
  6. A session start applies it, and the board then shows it applied and no longer waiting.
"""

from __future__ import annotations

import http.client
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

HARNESS_ROOT = pathlib.Path(__file__).resolve().parent.parent
SERVE_PY = HARNESS_ROOT / "dashboard" / "serve.py"
VIBE_PY = HARNESS_ROOT / "project" / ".vibe" / "vibe.py"
INSTALL_PY = HARNESS_ROOT / "install.py"


def run(cwd: pathlib.Path, *args: str) -> tuple[int, str]:
    p = subprocess.run(list(args), cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    return p.returncode, p.stdout + p.stderr


class TestBoardHelper(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = pathlib.Path(cls.tmp.name) / "projects"
        cls.repo = cls.root / "Demo"
        cls.repo.mkdir(parents=True)
        run(cls.repo, "git", "init", "-b", "main")
        run(cls.repo, "git", "config", "user.email", "t@t.c")
        run(cls.repo, "git", "config", "user.name", "T")
        rc, out = run(HARNESS_ROOT, sys.executable, str(INSTALL_PY), "--project", str(cls.repo), "--name", "Demo")
        assert rc == 0, out
        for vid, title, kind in (("V-1", "Crash on save", "bug"), ("V-2", "Rename the tab", "task"), ("V-3", "DECIDE: ship the importer?", "decide")):
            run(cls.repo, sys.executable, str(cls.repo / ".vibe" / "vibe.py"), "defer", title, "--kind", kind, "--id", vid)
        run(cls.repo, "git", "add", "-A")
        run(cls.repo, "git", "commit", "-m", "Session: seed")
        cls.proc = subprocess.Popen(
            [sys.executable, str(SERVE_PY), "--port", "0", "--root", str(cls.root)],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
        )
        line = cls.proc.stdout.readline()
        m = re.search(r"http://127\.0\.0\.1:(\d+)/", line)
        assert m, f"the helper did not start: {line!r}"
        cls.port = int(m.group(1))
        cls.host = f"127.0.0.1:{cls.port}"
        status, headers, page = cls.http("GET", "/")
        assert status == 200, page[:200]
        cls.page, cls.page_headers = page, headers
        cls.token = json.loads(re.search(r'<script[^>]*id="board-data"[^>]*>(.*?)</script>', page, re.S).group(1))["live"]["token"]

    @classmethod
    def tearDownClass(cls) -> None:
        cls.proc.terminate()
        cls.proc.wait(timeout=10)
        cls.proc.stdout.close()
        cls.tmp.cleanup()

    @classmethod
    def http(cls, method: str, path: str, body: object = None, **headers: str) -> tuple[int, dict[str, str], str]:
        conn = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=30)
        hdrs = {"Host": cls.host, **{k.replace("_", "-"): v for k, v in headers.items()}}
        data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode("utf-8"))
        conn.request(method, path, body=data, headers=hdrs)
        res = conn.getresponse()
        text = res.read().decode("utf-8", errors="replace")
        conn.close()
        return res.status, {k.lower(): v for k, v in res.getheaders()}, text

    def post(self, path: str, body: object, **override: str) -> tuple[int, dict]:
        headers = {"Origin": f"http://{self.host}", "Content_Type": "application/json", "X_Board_Token": self.token, **override}
        headers = {k: v for k, v in headers.items() if v is not None}
        status, _, text = self.http("POST", path, body, **headers)
        return status, json.loads(text or "{}")

    def outbox(self) -> list[str]:
        d = self.repo / ".vibe" / ".local" / "board-outbox"
        return sorted(p.name for p in d.glob("*.json")) if d.is_dir() else []

    def demo(self, snap: dict) -> dict:
        return next(p for p in snap["projects"] if p["name"] == "Demo")

    def test_1_the_page_is_the_live_board_under_a_content_policy(self) -> None:
        self.assertIn("<title>Board</title>", self.page)
        self.assertGreater(len(self.token), 30)
        policy = self.page_headers["content-security-policy"]
        nonce = re.search(r"script-src 'nonce-([^']+)'", policy).group(1)
        self.assertIn("default-src 'none'", policy)
        self.assertIn("connect-src 'self'", policy)
        self.assertNotIn("unsafe-inline", policy)
        scripts = re.findall(r"<script([^>]*)>", self.page)
        self.assertEqual(len(scripts), 3)
        for attrs in scripts:  # every script that runs carries the nonce; the data block is not a script that runs
            self.assertTrue(f'nonce="{nonce}"' in attrs or 'type="application/json"' in attrs, attrs)
        self.assertIn(f'<style nonce="{nonce}">', self.page)
        self.assertEqual(self.page_headers["cache-control"], "no-store")
        self.assertEqual(json.loads(self.http("GET", "/api/health")[2]), {"app": "vibe-board"})

    def test_2_only_its_own_address_and_page_may_talk_to_it(self) -> None:
        ask = {"project": "Demo", "op": "done", "id": "V-2"}
        before = self.outbox()
        self.assertEqual(self.http("GET", "/", Host="evil.example")[0], 403)  # a domain re-pointed at this machine
        self.assertEqual(self.http("GET", "/api/snapshot")[0], 403)  # the data needs the secret
        self.assertEqual(self.http("GET", "/api/snapshot", X_Board_Token="guess")[0], 403)
        self.assertEqual(self.http("GET", "/api/snapshot", X_Board_Token=self.token)[0], 200)
        self.assertEqual(self.post("/api/request", ask, Host="evil.example")[0], 403)
        self.assertEqual(self.post("/api/request", ask, Origin="https://evil.example")[0], 403)  # another website's page
        self.assertEqual(self.post("/api/request", ask, Origin=None)[0], 403)
        self.assertEqual(self.post("/api/request", ask, X_Board_Token="guess"), (403, {"error": "reload"}))
        self.assertEqual(self.post("/api/request", ask, X_Board_Token=None)[0], 403)
        self.assertEqual(self.post("/api/request", ask, Content_Type="text/plain")[0], 415)  # what a plain web form can send
        self.assertEqual(self.http("OPTIONS", "/api/request", Origin="https://evil.example")[0], 501)  # no cross-site preflight passes
        self.assertEqual(self.post("/api/request", b"{not json")[0], 400)
        self.assertEqual(self.post("/api/nothing", ask)[0], 404)
        self.assertEqual(self.outbox(), before)  # none of it wrote anything

    def test_3_a_change_is_checked_before_it_is_accepted(self) -> None:
        before = self.outbox()
        for bad, word in (
            ({"project": "Nope", "op": "done", "id": "V-2"}, "not a project the board can change"),
            ({"project": "../Demo", "op": "done", "id": "V-2"}, "not a project the board can change"),
            ({"project": str(self.repo), "op": "done", "id": "V-2"}, "not a project the board can change"),
            ({"project": "Knowledge Base", "op": "done", "id": "V-2"}, "not a project the board can change"),
            ({"project": "Demo", "op": "delete", "id": "V-2"}, "Unknown change"),
            ({"project": "Demo", "op": "done", "id": "V-404"}, "no longer in the Vault"),
            ({"project": "Demo", "op": "kind", "id": "V-2", "kind": "epic"}, "Unknown kind"),
            ({"project": "Demo", "op": "note", "id": "V-2", "text": "  "}, "Nothing was written"),
            ({"project": "Demo", "op": "new", "title": ""}, "needs a title"),
        ):
            status, data = self.post("/api/request", bad)
            self.assertEqual(status, 400, bad)
            self.assertIn(word, data["error"], bad)
        self.assertEqual(self.outbox(), before)

    def test_4_to_6_a_change_waits_outside_git_can_be_undone_and_is_applied_by_a_start(self) -> None:
        tracked = run(self.repo, "git", "status", "--porcelain")[1]
        status, data = self.post("/api/request", {"project": "Demo", "op": "done", "id": "V-1"})
        self.assertEqual(status, 200, data)
        self.assertEqual(data["text"], "`V-1` marked fixed")
        self.assertEqual(self.outbox(), [data["rid"] + ".json"])
        self.assertEqual(run(self.repo, "git", "status", "--porcelain")[1], tracked)  # nothing a commit could carry
        shown = {i["id"]: i for i in self.demo(data["snapshot"])["items"]}
        self.assertEqual((shown["V-1"]["status"], shown["V-1"]["waiting"]), ("done", [data["rid"]]))
        self.assertEqual(self.demo(data["snapshot"])["waiting"][0]["text"], "`V-1` marked fixed")
        self.assertIn('"status": "open"', (self.repo / ".vibe" / "vault.jsonl").read_text(encoding="utf-8").splitlines()[0])

        again, err = self.post("/api/request", {"project": "Demo", "op": "done", "id": "V-1"})  # a double click
        self.assertEqual((again, err["error"]), (400, "`V-1` was already done."))

        status, undone = self.post("/api/undo", {"project": "Demo", "rid": data["rid"]})
        self.assertEqual((status, undone["ok"]), (200, True))
        self.assertEqual(self.outbox(), [])
        self.assertEqual({i["id"]: i for i in self.demo(undone["snapshot"])["items"]}["V-1"]["status"], "open")
        self.assertFalse(self.post("/api/undo", {"project": "Demo", "rid": data["rid"]})[1]["ok"])
        self.assertFalse(self.post("/api/undo", {"project": "Demo", "rid": "../../vault"})[1]["ok"])

        # The owner's working set: close one, answer the call, add an item to do next.
        self.assertEqual(self.post("/api/request", {"project": "Demo", "op": "done", "id": "V-2", "reason": "wontdo"})[0], 200)
        self.assertEqual(self.post("/api/request", {"project": "Demo", "op": "answer", "id": "V-3", "text": "Ship it"})[0], 200)
        status, new = self.post("/api/request", {"project": "Demo", "op": "new", "title": "Export drops a row", "kind": "bug", "pick": True})
        self.assertEqual(status, 200, new)
        waiting = self.demo(new["snapshot"])
        fresh = next(i for i in waiting["items"] if i["new"])
        self.assertEqual((fresh["title"], fresh["picked"], fresh["kind"]), ("Export drops a row", ["main"], "bug"))
        self.assertEqual(len(waiting["waiting"]), 3)

        rc, start = run(self.repo, sys.executable, str(self.repo / ".vibe" / "vibe.py"), "start", "--no-fetch")
        self.assertEqual(rc, 0, start)
        self.assertIn("APPLIED FROM THE BOARD (3)", start)
        self.assertIn("PICKED BY THE USER FOR `main` (2)", start)
        status, _, text = self.http("GET", "/api/snapshot", X_Board_Token=self.token)
        after = self.demo(json.loads(text))
        self.assertEqual(after["waiting"], [])
        items = {i["id"]: i for i in after["items"]}
        self.assertEqual((items["V-2"]["status"], items["V-2"]["waiting"]), ("done", []))  # closed, and still shown: Done keeps 14 days
        self.assertTrue(items["V-2"]["resolution"].startswith("won't do (closed on the board)"))
        self.assertEqual(items["V-3"]["picked"], ["main"])
        real = next(i for i in after["items"] if i["title"] == "Export drops a row")
        self.assertFalse(real["new"])
        self.assertRegex(real["id"], r"^V-[0-9a-f]{4}$")
        self.assertTrue(after["engine"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
