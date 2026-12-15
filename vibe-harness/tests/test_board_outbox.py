#!/usr/bin/env python3
"""
The board's changes reach the sessions (2026-12-12): each promise as a test.
  1. A pick is shown first at the track's start, every start, until the item is done or unpicked.
  2. A change made on the board waits as one request file, is applied once by the next start
     through the same code as the typed verbs, and is reported line by line; a request that
     cannot apply is reported and remembered, never dropped silently.
  3. A waiting request can be taken back without a trace, and the board's preview of "what
     it will be" writes nothing.
  4. A request is checked when it is written and again when it is applied.
  5. Several tracks: the session that applies reads the report; every other track a change
     concerns finds it in its inbox, with a warning when its own thread names the item.
  6. A running session hears a change after its next tool call, and with the user's next message.
  7. Two commands cannot both write the Vault; a lock or a claim left by a dead command is taken over.
  8. The wrap applies what still waits, so its commit carries it.
  9. Changes keep the order they were made in, even several within one millisecond (2026-12-15).
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest
import unittest.mock

HARNESS_VIBE_DIR = pathlib.Path(__file__).resolve().parent.parent / "project" / ".vibe"
VIBE_PY = HARNESS_VIBE_DIR / "vibe.py"
HOOKS_PY = HARNESS_VIBE_DIR / "hooks.py"
sys.path.insert(0, str(HARNESS_VIBE_DIR))
import board_outbox  # noqa: E402
import core  # noqa: E402
import vault_ops  # noqa: E402

TODAY = core.today_str()


def run_cmd(cwd: pathlib.Path, *args: str, stdin: str | None = None) -> tuple[int, str, str]:
    proc = subprocess.run(
        list(args), cwd=str(cwd), capture_output=True, text=True, input=stdin,
        encoding="utf-8", errors="replace", timeout=60,
    )
    return proc.returncode, proc.stdout, proc.stderr


def vibe(repo: pathlib.Path, *args: str) -> tuple[int, str, str]:
    return run_cmd(repo, sys.executable, str(VIBE_PY), "--root", str(repo), *args)


def hook(repo: pathlib.Path, event: str, **data: object) -> str:
    payload = json.dumps({"cwd": str(repo), "session_id": "s1", **data})
    return run_cmd(repo, sys.executable, str(HOOKS_PY), event, stdin=payload)[1]


def make_repo(tmp: str, tracks: str = "") -> pathlib.Path:
    repo = pathlib.Path(tmp) / "repo"
    repo.mkdir()
    run_cmd(repo, "git", "init", "-b", "main")
    run_cmd(repo, "git", "config", "user.email", "test@example.com")
    run_cmd(repo, "git", "config", "user.name", "Tester")
    (repo / "README.md").write_text("demo\n", encoding="utf-8")
    run_cmd(repo, "git", "add", ".")
    run_cmd(repo, "git", "commit", "-m", "initial")
    args = ["init", "--name", "Demo"] + (["--tracks", tracks] if tracks else [])
    assert vibe(repo, *args)[0] == 0
    return repo


def vault(repo: pathlib.Path) -> dict[str, dict]:
    return {r["id"]: r for r in core.read_jsonl(repo / ".vibe" / "vault.jsonl")}


def ask(repo: pathlib.Path, **raw: object) -> dict:
    """What the board's helper does with a click: check it and leave it in the outbox."""
    return board_outbox.write_request(repo, core.load_config(repo)[0], raw)


class TestBoardOutbox(unittest.TestCase):
    def test_1_pick_is_shown_first_until_done_or_unpicked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(tmp)
            vibe(repo, "defer", "The save button loses the draft", "--kind", "bug", "--id", "V-1")
            vibe(repo, "defer", "DECIDE: keep the old importer?", "--id", "V-2")
            vibe(repo, "save", "--goal", "Redesign", "--next", "Build the settings screen")

            rc, out, _ = vibe(repo, "pick", "V-1")
            self.assertEqual(rc, 0, out)
            vibe(repo, "pick", "V-1")  # twice is once
            for _ in range(2):  # sticky: every start, not only the next one
                _, start, _ = vibe(repo, "start", "--no-fetch")
                self.assertIn("PICKED BY THE USER FOR `main` (1)", start)
                self.assertIn("`V-1` (bug): The save button loses the draft", start)
                self.assertLess(start.index("PICKED BY THE USER"), start.index("Active Thread"))
                self.assertLess(start.index("PICKED BY THE USER"), start.index("Build the settings screen"))

            vibe(repo, "pick", "V-2")
            vibe(repo, "unpick", "V-2")
            _, start, _ = vibe(repo, "start", "--no-fetch")
            self.assertNotIn("V-2", start)

            vibe(repo, "done", "V-1", "--reason", "fixed")
            _, start, _ = vibe(repo, "start", "--no-fetch")
            self.assertNotIn("PICKED BY THE USER", start)
            rc, _, err = vibe(repo, "pick", "V-1")
            self.assertNotEqual(rc, 0)
            self.assertIn("already done", err)

    def test_2_requests_apply_once_at_start_and_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(tmp)
            for i, (title, kind) in enumerate([("Crash on save", "bug"), ("Rename the tab", "task"), ("Sync is slow", "task"),
                                               ("Dark mode", "idea"), ("DECIDE: ship the importer?", "decide")], start=1):
                vibe(repo, "defer", title, "--kind", kind, "--id", f"V-{i}")
            run_cmd(repo, "git", "add", "-A")
            run_cmd(repo, "git", "commit", "-m", "Session: seed")

            ask(repo, op="done", id="V-1")
            ask(repo, op="kind", id="V-2", kind="bug")
            ask(repo, op="note", id="V-3", text="check the Odin too")
            ask(repo, op="park", id="V-4")
            ask(repo, op="new", title="The export  drops\nthe last row", kind="bug", pick=True)
            ask(repo, op="answer", id="V-5", text="Go with B")
            ask(repo, op="done", id="V-99", reason="wontdo")
            before = (repo / ".vibe" / "vault.jsonl").read_text(encoding="utf-8")
            self.assertEqual(len(board_outbox.pending(repo)), 7)
            self.assertIn("Crash on save", before)  # nothing touched yet

            rc, start, _ = vibe(repo, "start", "--no-fetch")
            self.assertEqual(rc, 0, start)
            self.assertIn("APPLIED FROM THE BOARD (7)", start)
            for line in ("`V-1` marked fixed", "`V-2` is now a bug", "note on `V-3`: “check the Odin too”",
                         "`V-4` parked until the user brings it back", "new bug for `main`, picked: The export drops the last row",
                         "`V-5` answered: “Go with B”", "NOT applied (done V-99): `V-99` is no longer in the Vault."):
                self.assertIn(line, start)
            self.assertLess(start.index("APPLIED FROM THE BOARD"), start.index("Active Thread"))
            self.assertIn("`.vibe/vault.jsonl`", start.split("Working Tree:")[1].splitlines()[0])  # the tree as it is now

            v = vault(repo)
            self.assertEqual(v["V-1"]["status"], "done")
            self.assertEqual(v["V-1"]["resolution"], f"fixed (marked on the board), {TODAY}")
            self.assertEqual(v["V-2"]["kind"], "bug")
            self.assertTrue(v["V-3"]["body"].endswith(f"→ {TODAY} (user, board): check the Odin too"))
            self.assertEqual((v["V-4"]["status"], v["V-4"]["until"]), ("parked", "the user brings it back"))
            new = next(r for r in v.values() if r["title"] == "The export drops the last row")
            self.assertEqual((new["kind"], new["status"]), ("bug", "open"))
            self.assertIn("RULING: Go with B", v["V-5"]["body"])
            baton = json.loads((repo / ".vibe" / "batons" / "main.json").read_text(encoding="utf-8"))
            self.assertEqual(baton["picks"], [new["id"], "V-5"])
            self.assertIn(f"↳ user, {TODAY}: RULING: Go with B", start)  # the answer is in front of the session

            outbox = board_outbox.outbox_dir(repo)
            self.assertEqual([p.name for p in outbox.iterdir()], [])
            _, again, _ = vibe(repo, "start", "--no-fetch")
            self.assertNotIn("APPLIED FROM THE BOARD", again)  # once
            self.assertIn("PICKED BY THE USER FOR `main` (2)", again)  # but the picks stay
            log = core.read_jsonl(repo / ".vibe" / ".local" / "board-applied.jsonl")
            self.assertEqual([r["outcome"] for r in log].count("skipped"), 1)
            self.assertEqual(len(board_outbox.recent_skips(repo)), 1)
            # The outbox and its log are never something a commit can carry:
            self.assertEqual(run_cmd(repo, "git", "status", "--porcelain", "--", ".vibe/.local")[1].strip(), "")

    def test_3_take_back_and_preview_write_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(tmp)
            vibe(repo, "defer", "Crash on save", "--kind", "bug", "--id", "V-1")
            cfg = core.load_config(repo)[0]
            on_disk = (repo / ".vibe" / "vault.jsonl").read_text(encoding="utf-8")
            req = ask(repo, op="done", id="V-1")
            new = ask(repo, op="new", title="A thing", kind="idea")

            rows, batons, waiting = board_outbox.preview(repo, cfg, core.read_jsonl(repo / ".vibe" / "vault.jsonl"))
            shown = {r["id"]: r for r in rows}
            self.assertEqual(shown["V-1"]["status"], "done")
            self.assertEqual(shown["V-1"]["_waiting"], [req["rid"]])
            fresh = next(r for r in rows if r.get("_new"))
            self.assertTrue(fresh["id"].startswith("NEW-"))
            self.assertEqual([w["rid"] for w in waiting], [req["rid"], new["rid"]])
            self.assertEqual((repo / ".vibe" / "vault.jsonl").read_text(encoding="utf-8"), on_disk)
            self.assertFalse((repo / ".vibe" / "batons" / "main.json").read_text(encoding="utf-8").count("NEW-"))

            self.assertTrue(board_outbox.cancel(repo, req["rid"]))
            self.assertFalse(board_outbox.cancel(repo, req["rid"]))  # already gone
            self.assertFalse(board_outbox.cancel(repo, "../../.vibe/vault"))  # never a path
            self.assertEqual([r["rid"] for r in board_outbox.pending(repo)], [new["rid"]])
            _, start, _ = vibe(repo, "start", "--no-fetch")
            self.assertIn("APPLIED FROM THE BOARD (1)", start)
            self.assertEqual(vault(repo)["V-1"]["status"], "open")  # the taken-back request never applied

    def test_4_a_request_is_checked_going_in_and_coming_out(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(tmp, tracks="desktop:D:apps/desktop/,android:M:platforms/android/")
            cfg = core.load_config(repo)[0]
            for bad in ({"op": "delete", "id": "D-1"}, {"op": "done", "id": "../x"}, {"op": "kind", "id": "D-1", "kind": "epic"},
                        {"op": "note", "id": "D-1", "text": "   "}, {"op": "new", "title": "", "track": "desktop"},
                        {"op": "new", "title": "x", "track": "ios"}, {"op": "pick", "id": "D-1"}, {"op": "retag", "id": "D-1", "to_track": "web"},
                        {"op": "done", "id": "D-1", "reason": "rm -rf"}, "not a dict"):
                with self.assertRaises(vault_ops.VaultError, msg=str(bad)):
                    board_outbox.clean(cfg, bad)
            ok = board_outbox.clean(cfg, {"op": "new", "title": "a\n b\t c" + "x" * 400, "track": "Desktop", "kind": "bug", "body": "l1\r\nl2\x00", "extra": "dropped"})
            self.assertEqual(len(ok["title"]), 300)
            self.assertTrue(ok["title"].startswith("a b c"))
            self.assertEqual((ok["track"], ok["body"]), ("desktop", "l1\nl2"))
            self.assertNotIn("extra", ok)
            # A file edited on disk into nonsense is reported, not applied:
            d = board_outbox.outbox_dir(repo)
            d.mkdir(parents=True)
            (d / "1700000000000-deadbeef.json").write_text('{"op": "kind", "id": "D-1", "kind": "epic"}', encoding="utf-8")
            (d / "1700000000001-deadbeef.json").write_text("{not json", encoding="utf-8")
            _, out, _ = vibe(repo, "load", "desktop")
            self.assertIn("NOT applied (kind D-1): Unknown kind `epic`.", out)
            self.assertEqual(out.count("NOT applied"), 2)

    def test_5_every_track_a_change_concerns_hears_of_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(tmp, tracks="desktop:D:apps/desktop/,android:M:platforms/android/")
            vibe(repo, "defer", "Tray icon is blurry", "--track", "desktop", "--id", "D-1")
            vibe(repo, "defer", "Widget crashes on rotate", "--track", "android", "--kind", "bug", "--id", "M-1")
            vibe(repo, "save", "--track", "android", "--goal", "Widget stability", "--next", "Reproduce M-1 on the tablet")
            ask(repo, op="done", id="M-1", reason="wontdo")
            ask(repo, op="note", id="D-1", text="do it the simple way")
            ask(repo, op="pick", id="D-1", track="desktop")

            _, start, _ = vibe(repo, "start", "--no-fetch")
            self.assertIn("**Board:** 3 change(s)", start)
            self.assertNotIn("APPLIED FROM THE BOARD", start)  # no track yet: nothing applied

            _, d_load, _ = vibe(repo, "load", "desktop")
            self.assertIn("APPLIED FROM THE BOARD (3)", d_load)
            self.assertIn("`M-1` closed, won't do", d_load)
            self.assertIn("PICKED BY THE USER FOR `desktop` (1)", d_load)
            self.assertIn(f"↳ user, {TODAY}: do it the simple way", d_load)
            self.assertNotIn("CROSS-TRACK INBOX", d_load)  # it read the report: no copy in its own inbox

            _, a_load, _ = vibe(repo, "load", "android")
            self.assertIn("CROSS-TRACK INBOX (1 ping(s) waiting for `android`)", a_load)
            self.assertIn("[from the user (board), " + TODAY + "] `M-1` closed, won't do", a_load)
            self.assertIn("Your current thread names this item", a_load)  # its baton says "Reproduce M-1"
            self.assertNotIn("APPLIED FROM THE BOARD", a_load)
            _, start2, _ = vibe(repo, "start", "--no-fetch")
            self.assertIn("⭐ 1 picked by the user", start2)

    def test_6_a_running_session_hears_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(tmp)
            vibe(repo, "defer", "Crash on save", "--kind", "bug", "--id", "V-1")
            self.assertEqual(hook(repo, "post-tool", tool_name="Bash", tool_input={}).strip(), "")  # nothing waits: silence
            self.assertEqual(hook(repo, "prompt", prompt="hi").strip(), "")

            ask(repo, op="note", id="V-1", text="only on Windows")
            out = json.loads(hook(repo, "post-tool", tool_name="Bash", tool_input={}))["hookSpecificOutput"]
            self.assertEqual(out["hookEventName"], "PostToolUse")
            self.assertIn("THE USER JUST CHANGED THIS ON THE BOARD (1)", out["additionalContext"])
            self.assertIn("note on `V-1`: “only on Windows”", out["additionalContext"])
            self.assertIn("(user, board): only on Windows", vault(repo)["V-1"]["body"])
            self.assertEqual(hook(repo, "post-tool", tool_name="Bash", tool_input={}).strip(), "")  # once
            # The session's track is not known from a hook, so the change also waits in the inbox for a later start:
            _, start, _ = vibe(repo, "start", "--no-fetch")
            self.assertIn("[from the user (board), " + TODAY + "] note on `V-1`", start)

            ask(repo, op="done", id="V-1")
            out = json.loads(hook(repo, "prompt", prompt="carry on"))["hookSpecificOutput"]
            self.assertEqual(out["hookEventName"], "UserPromptSubmit")
            self.assertIn("`V-1` marked fixed", out["additionalContext"])

    def test_7_one_writer_and_dead_holders_are_taken_over(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(tmp)
            vibe(repo, "defer", "Crash on save", "--kind", "bug", "--id", "V-1")
            with vault_ops.state_lock(repo):
                with self.assertRaises(TimeoutError):
                    with vault_ops.state_lock(repo, wait=0.3):
                        self.fail("two writers held the lock at once")
                rc, _, err = vibe(repo, "note", "V-1", "blocked")  # a real command waits, then says why
                self.assertNotEqual(rc, 0)
                self.assertIn("has been held for over 10s by another vibe command", err)
                self.assertNotIn("Traceback", err)
            self.assertFalse((repo / ".vibe" / ".local" / "state.lock").exists())
            lock = repo / ".vibe" / ".local" / "state.lock"
            lock.write_text("999999", encoding="ascii")
            os.utime(lock, (time.time() - 300, time.time() - 300))
            with vault_ops.state_lock(repo, wait=0.5):  # a lock left five minutes ago is nobody's
                pass
            self.assertFalse(lock.exists())

            # A request claimed by a start that died goes back in the queue and applies:
            req = ask(repo, op="done", id="V-1")
            f = board_outbox.outbox_dir(repo) / f"{req['rid']}.json"
            claimed = f.with_suffix(".claimed")
            f.rename(claimed)
            _, fresh, _ = vibe(repo, "board")
            self.assertIn("nothing waiting", fresh)  # a live claim is left alone
            old = time.time() - board_outbox.ORPHAN_SECONDS - 5
            os.utime(claimed, (old, old))
            _, later, _ = vibe(repo, "board")
            self.assertIn("`V-1` marked fixed", later)
            self.assertEqual(vault(repo)["V-1"]["status"], "done")

    def test_8_the_wrap_applies_what_still_waits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(tmp)
            vibe(repo, "defer", "Crash on save", "--kind", "bug", "--id", "V-1")
            vibe(repo, "save", "--goal", "Redesign", "--next", "Settings", "--if-fails", "inline", "--confirm", "Variant B")
            ask(repo, op="done", id="V-1")
            rc, out, _ = vibe(repo, "end", "--did", "built it", "--skip-check")
            self.assertIn("APPLIED FROM THE BOARD (1)", out)
            self.assertEqual(vault(repo)["V-1"]["status"], "done")
            self.assertIn('git add -- ".vibe/vault.jsonl"', out)  # and the wrap names the Vault to commit

    def test_9_changes_keep_their_order_within_one_millisecond(self) -> None:
        # Found on a Mac, 2026-12-15: two clicks in the same millisecond were ordered by their random suffix.
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(tmp)
            vibe(repo, "defer", "Crash on save", "--kind", "bug", "--id", "V-1")
            frozen = time.time()
            with unittest.mock.patch.object(board_outbox.time, "time", return_value=frozen):
                made = [ask(repo, op="note", id="V-1", text=f"note {i}")["rid"] for i in range(12)]
            self.assertEqual([r["rid"] for r in board_outbox.pending(repo)], made)
            self.assertEqual(len(set(made)), len(made))
            for rid in made:
                self.assertRegex(rid, board_outbox.RID_RE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
