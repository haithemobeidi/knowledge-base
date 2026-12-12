#!/usr/bin/env python3
"""
The migration keeps every word (Checkpoint D-124, 2026-12-11): each promise as a test.
  1. A long ledger item arrives in the Vault byte for byte; `vibe show` prints it whole.
  2. An item tagged for several tracks is in each of them (list and count line).
  3. The newest handoff entry arrives whole (multi-line fields, Status, Confirm); an
     older entry's field never leaks into the baton.
  4. Every NEXT ACTION line is kept; the rest of CURRENT_STATE becomes docs/APP_STATE.md.
  5. .claude/settings.json is merged: own permissions kept, hooks and dead status line replaced.
  6. Work committed after a track's last handoff stays flagged after the migration
     commit, until that track saves for itself.
  7. `end` refuses a baton with no If-it-fails or Confirm.
  8. Lessons keep their track, their continuation lines and their waiting state.
  9. An item's last-changed day is its newest dated line, else the day it was opened:
     never the day the move ran (found by the board, 2026-12-12).
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

HARNESS_ROOT = pathlib.Path(__file__).resolve().parent.parent
MIGRATE_PY = HARNESS_ROOT / "migrate_v2.py"


def run(cwd: pathlib.Path, *args: str) -> tuple[int, str, str]:
    p = subprocess.run(list(args), cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    return p.returncode, p.stdout, p.stderr


LONG_TAIL = " ".join(f"word{i}" for i in range(450))  # ~3,500 chars, well past the old 2,000 cap
LEDGER = (
    "# Ledger\n\n"
    "- [ ] D-117 →desktop (2026-11-29, founder, at the end: \"i want to see a redesign\") **A CLICK-THROUGH REDESIGN MOCK.** "
    "First-line remainder after the title must survive.\n"
    f"  → 2026-11-30 (desktop): first pass built. {LONG_TAIL}\n"
    "  → 2026-12-10 (desktop): AF built and tester-proven.\n"
    "- [ ] M-104 →ios/desktop/android (2026-09-27, mobile) **A FORM IN THE APP FOR FEEDBACK.**\n"
    "- [ ] D-110 →desktop (2026-11-19) DECIDE: WHAT ELSE OF THE RIVAL'S PARITY GETS BUILT?\n"
    "- [~] S-9 →steamos (2026-11-01) **LOG ANY GAME ON THE DECK.**\n"
    "  → PARKED 2026-11-02 until the Odin test build passes\n"
    "- [x] D-66 →desktop (2026-09-26) **CLOSED THING.**\n"
)
STATE = (
    "# State\n\n**Build status:** green\n\n"
    "## 📍 NEXT ACTION — desktop\n\n"
    "**The game page (D-117): AF passed. Next: AH.**\n\n"
    + "".join(f"{i}. step {i}: " + "detail " * 60 + "\n" for i in range(1, 7))
    + "\n## 📍 NEXT ACTION — steamos\n\n**1.0.1 on the Odin.**\n\n"
    "## Shipped\n\n- Desktop 1.9.0 LIVE (2026-11-29).\n\n"
    "## Shared services\n\n- Server deploys do not run migrations.\n"
)
OLD_ENTRY = (
    "## 2026-12-01 10:00 | desktop | old\n"
    "**Status:** yellow\n**Changed:** old work\n**Next:** old next\n**If it fails:** old fallback\n"
    "**Confirm:** OLD CONFIRM MUST NOT LEAK\n\n"
)
NEW_ENTRY = (
    "## 2026-12-10 23:48 | desktop | D-117 AF built\n"
    "**Status:** green: pnpm check 4/4.\n"
    "**Changed:** the game page:\n- GamePage and GameHead\n- the Monogram\n"
    "**Next:** the story card in every state, then AG.\n"
    "**If it fails:** a 402 means entitlement.\n"
)


class TestLosslessMigration(unittest.TestCase):
    def test_migration_keeps_every_word(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp) / "repo"
            (repo / ".claude" / "scripts").mkdir(parents=True)
            (repo / "docs").mkdir()
            (repo / "platforms" / "decky").mkdir(parents=True)
            run(repo, "git", "init", "-b", "main")
            run(repo, "git", "config", "user.email", "t@t.c")
            run(repo, "git", "config", "user.name", "T")
            (repo / "CLAUDE.md").write_text("# App\n- rule\n", encoding="utf-8")
            (repo / ".claude" / "protocol.json").write_text(json.dumps({
                "protocol_version": 2, "check_command": "", "push_policy": "standing",
                "tracks": [
                    {"name": "desktop", "prefix": "D", "owns": ["apps/desktop/"]},
                    {"name": "android", "prefix": "M", "owns": ["platforms/android/"], "aliases": ["mobile"]},
                    {"name": "ios", "prefix": "I", "owns": ["platforms/ios/"]},
                    {"name": "steamos", "prefix": "S", "owns": ["platforms/decky/"]},
                ],
            }), encoding="utf-8")
            (repo / ".claude" / "settings.json").write_text(json.dumps({
                "statusLine": {"type": "command", "command": "python \"$CLAUDE_PROJECT_DIR/.claude/scripts/statusline.py\""},
                "permissions": {"allow": ["Bash(pnpm check)", "Bash(python .claude/scripts/end-derive.py)"]},
                "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "python .claude/scripts/session-start-context.py"}]}]},
            }), encoding="utf-8")
            (repo / "docs" / "SESSION_LEDGER.md").write_text(LEDGER, encoding="utf-8")
            (repo / "docs" / "CURRENT_STATE.md").write_text(STATE, encoding="utf-8")
            (repo / "docs" / "LESSONS_QUEUE.md").write_text(
                "# Lessons\n\n- [ ] (2026-12-08, desktop) Whisper drops repeats.\n  measured on a real take\n"
                "- [~] (2026-11-29, steamos) Mic from a Decky plugin. **Waits on** a retest.\n",
                encoding="utf-8",
            )
            handoff = repo / "docs" / "HANDOFF_LOG.md"
            handoff.write_text("# Handoff\n\n" + OLD_ENTRY + "## 2026-11-29 17:30 | steamos | S-12 published\n**Next:** recheck B\n\n", encoding="utf-8")
            run(repo, "git", "add", ".")
            run(repo, "git", "commit", "-m", "Session (steamos): handoff")
            # steamos works on after its last handoff and never wraps:
            (repo / "platforms" / "decky" / "main.py").write_text("print(1)\n", encoding="utf-8")
            run(repo, "git", "add", ".")
            run(repo, "git", "commit", "-m", "Decky: unwrapped work")
            with open(handoff, "a", encoding="utf-8") as f:
                f.write(NEW_ENTRY)
            run(repo, "git", "add", ".")
            run(repo, "git", "commit", "-m", "Session (desktop): AF")

            rc, out, err = run(HARNESS_ROOT, sys.executable, str(MIGRATE_PY), str(repo), "--apply")
            self.assertEqual(rc, 0, out + err)
            run(repo, "git", "add", "-A")
            run(repo, "git", "commit", "-m", "Migrate to vibe-harness")
            vibe = [sys.executable, str(repo / ".vibe" / "vibe.py")]

            # 1. Whole items, byte for byte:
            rows = [json.loads(ln) for ln in (repo / ".vibe" / "vault.jsonl").read_text(encoding="utf-8").splitlines()]
            d117 = next(r for r in rows if r["id"] == "D-117")
            original = LEDGER[LEDGER.index("- [ ] D-117"):LEDGER.index("- [ ] M-104")].rstrip("\n")
            self.assertEqual(d117["body"], original)
            self.assertGreater(len(d117["body"]), 3000)
            self.assertNotIn("D-66", {r["id"] for r in rows})
            _, shown, _ = run(repo, *vibe, "show", "D-117")
            self.assertIn("First-line remainder after the title must survive.", shown)
            self.assertIn("word449", shown)
            self.assertIn("AF built and tester-proven.", shown)
            run(repo, *vibe, "note", "D-117", "AG passed.", "--track", "desktop")
            _, shown2, _ = run(repo, *vibe, "show", "D-117")
            self.assertTrue(shown2.rstrip().endswith("(desktop): AG passed."))
            self.assertIn("word449", shown2)
            s9 = next(r for r in rows if r["id"] == "S-9")
            self.assertEqual((s9["status"], s9["until"]), ("parked", "the Odin test build passes"))

            # 9. Last-changed is each item's own newest dated line, else the day it was opened;
            #    grouped by that day, the rows do not pile up on the day the move ran:
            by_day: dict[str, list[str]] = {}
            for r in rows:
                by_day.setdefault(r["updated_at"], []).append(r["id"])
            self.assertEqual(by_day, {
                "2026-12-10": ["D-117"],  # its newest progress line, not its first
                "2026-09-27": ["M-104"],  # no progress line: the day it was opened
                "2026-11-19": ["D-110"],
                "2026-11-02": ["S-9"],  # the PARKED line is a dated line too
            })

            rc_k, _, _ = run(repo, *vibe, "kind", "M-104", "bug")
            self.assertEqual(rc_k, 0)
            _, bl, _ = run(repo, *vibe, "load", "ios")
            self.assertIn("1 bug", bl)

            # 2. A multi-track item is in each named track:
            for t in ("ios", "desktop", "android"):
                _, lst, _ = run(repo, *vibe, "list", "--track", t)
                self.assertIn("M-104", lst, t)
            _, lst_s, _ = run(repo, *vibe, "list", "--track", "steamos")
            self.assertNotIn("M-104", lst_s)

            # 3 + 4. The newest entry whole, nothing from the old one; every NEXT ACTION line kept:
            _, brief, _ = run(repo, *vibe, "load", "desktop")
            self.assertIn("green: pnpm check 4/4.", brief)
            self.assertIn("- GamePage and GameHead", brief)
            self.assertIn("- the Monogram", brief)
            self.assertIn("the story card in every state, then AG.", brief)
            self.assertNotIn("OLD CONFIRM MUST NOT LEAK", brief)
            self.assertNotIn("old fallback", brief)
            self.assertIn("6. step 6: " + "detail " * 59 + "detail", brief)
            self.assertIn("**Vault:**", brief)
            self.assertIn("your call", brief)
            self.assertNotIn("D-110", brief)
            app_state = (repo / "docs" / "APP_STATE.md").read_text(encoding="utf-8")
            self.assertIn("Desktop 1.9.0 LIVE (2026-11-29).", app_state)
            self.assertIn("Server deploys do not run migrations.", app_state)
            self.assertNotIn("NEXT ACTION", app_state.split("-->", 1)[1])

            # 5. Settings merged:
            st = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
            self.assertIn("Bash(pnpm check)", st["permissions"]["allow"])
            self.assertFalse(any(".claude/scripts/" in a for a in st["permissions"]["allow"]))
            self.assertIn(".vibe/statusline.py", st["statusLine"]["command"])
            self.assertIn(".vibe/hooks.py", json.dumps(st["hooks"]))
            self.assertNotIn("session-start-context", json.dumps(st["hooks"]))
            self.assertEqual(json.dumps(st["hooks"]).count("hooks.py\\\" rules"), 2)  # at start and after compaction
            rules = subprocess.run(
                [sys.executable, str(repo / ".vibe" / "hooks.py"), "rules"], input=json.dumps({"cwd": str(repo)}),
                capture_output=True, text=True, encoding="utf-8", timeout=30,
            )
            card = json.loads(rules.stdout)["hookSpecificOutput"]["additionalContext"]
            self.assertTrue(card.startswith("## Session rules (vibe-harness)"))
            self.assertLess(len(card), 9000)
            sl = subprocess.run(
                [sys.executable, str(repo / ".vibe" / "statusline.py")], input=json.dumps({"workspace": {"current_dir": str(repo)}}),
                capture_output=True, text=True, encoding="utf-8", timeout=30,
            )
            self.assertEqual(sl.returncode, 0, sl.stderr)
            # M-104 became a bug above, and that change is not committed yet:
            self.assertEqual(sl.stdout, "desktop | main | 1 dirty | 1 bug, 1 your call, 1 task")

            # 6. steamos's unwrapped commit is still flagged, desktop's is not; a save clears it:
            _, s_brief, _ = run(repo, *vibe, "load", "steamos")
            self.assertIn("UNWRAPPED WORK", s_brief)
            self.assertIn("Decky: unwrapped work", s_brief)
            self.assertNotIn("UNWRAPPED WORK", brief)
            run(repo, *vibe, "save", "--track", "steamos", "--did", "looked at it")
            run(repo, "git", "add", "-A")
            run(repo, "git", "commit", "-m", "Session (steamos): baton")
            _, s_brief2, _ = run(repo, *vibe, "load", "steamos")
            self.assertNotIn("UNWRAPPED WORK", s_brief2)

            # 7. `end` needs If-it-fails and Confirm (the desktop baton has no Confirm):
            rc_end, end_out, _ = run(repo, *vibe, "end", "--track", "desktop", "--skip-check")
            self.assertNotEqual(rc_end, 0)
            self.assertIn("--confirm", end_out)

            # 8. Lessons keep track, continuation lines and waiting state:
            lessons = [json.loads(ln) for ln in (repo / ".vibe" / "lessons.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual([(x["track"], x["status"]) for x in lessons], [("desktop", "open"), ("steamos", "waiting")])
            self.assertIn("measured on a real take", lessons[0]["lesson"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
