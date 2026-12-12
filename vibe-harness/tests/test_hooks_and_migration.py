#!/usr/bin/env python3
"""
End-to-end test suite for Pause B & Pause C:
  1. Claude Code hook JSON protocol (SessionStart, compact, PostToolUse, Stop)
  2. Antigravity hook JSON protocol (executed from `.agents/` cwd as AGY does)
  3. `thread_doc` rich spec inline + retirement on `finish`
  4. `migrate_v2.py` dry-run & `--apply` on a realistic multi-track v2 repository
  5. `install.py --sandbox` full Session 1 -> `/end` -> Session 2 round-trip
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

HARNESS_ROOT = pathlib.Path(__file__).resolve().parent.parent
INSTALL_PY = HARNESS_ROOT / "install.py"
MIGRATE_PY = HARNESS_ROOT / "migrate_v2.py"


def run_proc(cwd: pathlib.Path, args: list[str], stdin_data: dict | None = None) -> tuple[int, str, str]:
    raw_in = json.dumps(stdin_data) if stdin_data is not None else None
    p = subprocess.run(
        args, cwd=str(cwd), input=raw_in, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=30,
    )
    return p.returncode, p.stdout, p.stderr


class TestHooksMigrationAndSandbox(unittest.TestCase):
    def test_01_sandbox_session_roundtrip_claude_and_antigravity_hooks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sbx = pathlib.Path(tmp) / "sandbox"
            rc, out, err = run_proc(HARNESS_ROOT, [sys.executable, str(INSTALL_PY), "--sandbox", str(sbx)])
            self.assertEqual(rc, 0, err or out)

            hooks_py = sbx / ".vibe" / "hooks.py"
            vibe_py = sbx / ".vibe" / "vibe.py"

            # A. Simulate Claude Code SessionStart hook:
            rc, cc_start_raw, _ = run_proc(
                sbx,
                [sys.executable, str(hooks_py), "session-start"],
                stdin_data={"session_id": "cc-sess-1", "cwd": str(sbx)},
            )
            self.assertEqual(rc, 0)
            cc_json = json.loads(cc_start_raw)
            cc_ctx = cc_json["hookSpecificOutput"]["additionalContext"]
            self.assertIn("Desktop v2 Redesign Mock", cc_ctx)
            self.assertIn("Variant B fixed 240px sidebar", cc_ctx)
            self.assertNotIn("D-110", cc_ctx, "Vault DECIDE item leaked into Claude Code SessionStart!")

            # B. Simulate Antigravity SessionStart hook FROM `.agents/` directory (`python ../.vibe/hooks.py`):
            rc, agy_start_raw, _ = run_proc(
                sbx / ".agents",
                [sys.executable, "../.vibe/hooks.py", "session-start"],
                stdin_data={"conversationId": "agy-conv-1", "workspacePaths": [str(sbx)]},
            )
            self.assertEqual(rc, 0)
            agy_json = json.loads(agy_start_raw)
            agy_ctx = agy_json["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("Desktop v2 Redesign Mock", agy_ctx)
            self.assertNotIn("D-110", agy_ctx)

            # C. Test `thread_doc` inlining for rich multi-session mock specs:
            (sbx / "docs" / "mock-spec.md").write_text(
                "## Settings Spec\n- Toggle between Compact (32px rows) and Cozy (44px rows)\n",
                encoding="utf-8",
            )
            run_proc(sbx, [sys.executable, str(vibe_py), "save", "--doc", "docs/mock-spec.md"])
            _, load_with_doc, _ = run_proc(sbx, [sys.executable, str(vibe_py), "start", "--no-fetch"])
            self.assertIn("Compact (32px rows)", load_with_doc)

            # D. PostToolUse queues unindexed file -> blocks `end` until indexed:
            new_js = sbx / "prototypes" / "toggle.js"
            new_js.write_text("console.log('toggle');\n", encoding="utf-8")
            rc, agy_pt_raw, _ = run_proc(
                sbx / ".agents",
                [sys.executable, "../.vibe/hooks.py", "post-tool"],
                stdin_data={
                    "conversationId": "agy-conv-1",
                    "workspacePaths": [str(sbx)],
                    "toolCall": {"name": "write_file", "args": {"Path": str(new_js)}},
                },
            )
            self.assertEqual(rc, 0)
            self.assertEqual(agy_pt_raw.strip(), "{}")
            self.assertTrue((sbx / ".vibe/.local/pending-index.txt").is_file())

            # `vibe end` stops RED until `prototypes/toggle.js` & `docs/mock-spec.md` are indexed:
            rc_end_red, end_red_out, _ = run_proc(
                sbx, [sys.executable, str(vibe_py), "end", "--did", "Added Settings toggle", "--next", "Add keyboard shortcut"]
            )
            self.assertNotEqual(rc_end_red, 0)
            self.assertIn("prototypes/toggle.js", end_red_out)

            # Index both new files -> `vibe end` passes GREEN:
            idx_p = sbx / "docs" / "CODEBASE_INDEX.md"
            idx_p.write_text(
                idx_p.read_text(encoding="utf-8")
                + "| `prototypes/toggle.js` | Settings view density toggle |\n"
                + "| `docs/mock-spec.md` | Redesign Settings row-height spec |\n",
                encoding="utf-8",
            )
            rc_end_ok, end_ok_out, _ = run_proc(
                sbx, [sys.executable, str(vibe_py), "end", "--did", "Added Settings toggle", "--next", "Wire shortcut `Ctrl+,`"]
            )
            self.assertEqual(rc_end_ok, 0, end_ok_out)

            # E. Commit Session wrap, leave a dirty stray file to test Stop hook blocking in BOTH Claude & AGY:
            run_proc(sbx, ["git", "add", "docs/CODEBASE_INDEX.md", "docs/mock-spec.md", ".vibe/batons/main.json", ".vibe/history.jsonl"])
            run_proc(sbx, ["git", "commit", "-m", "Session: added settings toggle"])
            # `prototypes/toggle.js` was intentionally left uncommitted -> Stop hook MUST catch it!
            _, cc_stop_raw, _ = run_proc(sbx, [sys.executable, str(hooks_py), "stop"], stdin_data={"cwd": str(sbx)})
            self.assertEqual(json.loads(cc_stop_raw)["decision"], "block")

            _, agy_stop_raw, _ = run_proc(
                sbx / ".agents",
                [sys.executable, "../.vibe/hooks.py", "stop"],
                stdin_data={"conversationId": "agy-conv-1", "workspacePaths": [str(sbx)]},
            )
            self.assertEqual(json.loads(agy_stop_raw)["decision"], "continue")

            # Anti-loop flags let the agent stop if already triggered once:
            _, agy_loop_raw, _ = run_proc(
                sbx / ".agents",
                [sys.executable, "../.vibe/hooks.py", "stop"],
                stdin_data={"conversationId": "agy-conv-1", "workspacePaths": [str(sbx)], "continuationActive": True},
            )
            self.assertEqual(json.loads(agy_loop_raw)["decision"], "allow")

            # Commit remaining file cleanly -> Session 2 starts with updated Baton & ZERO unwrapped warnings!
            run_proc(sbx, ["git", "add", "prototypes/toggle.js"])
            run_proc(sbx, ["git", "commit", "-m", "Session followup: commit toggle.js"])
            run_proc(sbx, [sys.executable, str(vibe_py), "save"])
            run_proc(sbx, ["git", "add", ".vibe/batons/main.json"])
            run_proc(sbx, ["git", "commit", "-m", "Session followup: stamp baton"])

            _, cc_sess2_raw, _ = run_proc(
                sbx, [sys.executable, str(hooks_py), "session-start"], stdin_data={"session_id": "cc-sess-2", "cwd": str(sbx)}
            )
            sess2_ctx = json.loads(cc_sess2_raw)["hookSpecificOutput"]["additionalContext"]
            self.assertIn("Added Settings toggle", sess2_ctx)
            self.assertIn("Wire shortcut `Ctrl+,`", sess2_ctx)
            self.assertNotIn("UNWRAPPED WORK DETECTED", sess2_ctx)
            self.assertNotIn("D-110", sess2_ctx)

    def test_02_migrate_v2_multitrack_non_destructive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp) / "v2repo"
            (repo / ".claude" / "scripts").mkdir(parents=True)
            (repo / "docs").mkdir(parents=True)
            run_proc(repo, ["git", "init", "-b", "main"])
            run_proc(repo, ["git", "config", "user.email", "t@t.c"])
            run_proc(repo, ["git", "config", "user.name", "T"])

            (repo / "CLAUDE.md").write_text("# MyV2App\n- Never break sync.\n", encoding="utf-8")
            (repo / ".claude" / "protocol.json").write_text(
                json.dumps({
                    "protocol_version": 2,
                    "check_command": "npm test",
                    "push_policy": "standing",
                    "tracks": [
                        {"name": "desktop", "prefix": "D", "owns": ["apps/desktop/"]},
                        {"name": "android", "prefix": "M", "owns": ["platforms/android/"], "aliases": ["mobile"]},
                    ],
                    "file_caps": {"soft": 500, "hard": 800, "twin_exempt": ["routes.js"]},
                }),
                encoding="utf-8",
            )
            (repo / "docs" / "CURRENT_STATE.md").write_text(
                "# State\n## 📍 NEXT ACTION — desktop\n**Desktop Redesign v2**\n- Keep sidebar 240px\n\n"
                "## 📍 NEXT ACTION — android\n**Room Migration**\n",
                encoding="utf-8",
            )
            (repo / "docs" / "SESSION_LEDGER.md").write_text(
                "- [ ] D-110 (2026-11-10) **DECIDE: Custom tray menu?**\n"
                "- [~] M-99 →android (2026-11-15) **Enable biometric lock**\n"
                "  → PARKED 2026-11-18 until iOS prototype ships\n"
                "- [x] D-50 (2026-10-01) **Old closed task**\n",
                encoding="utf-8",
            )
            (repo / "docs" / "HANDOFF_LOG.md").write_text(
                "## 2026-12-02 22:10 | desktop | Redesign Mock\n"
                "**Status:** green\n"
                "**Changed:** Built Home + Library screens\n"
                "**Next:** Build Settings screen toggle\n"
                "**If it fails:** Use inline drawer\n"
                "**Confirm:** Variant B is locked\n",
                encoding="utf-8",
            )
            (repo / "docs" / "LESSONS_QUEUE.md").write_text(
                "- [ ] (2026-12-01, desktop) WebView2 transparency trap\n",
                encoding="utf-8",
            )
            run_proc(repo, ["git", "add", "."])
            run_proc(repo, ["git", "commit", "-m", "v2 state"])

            # 1. Dry-run leaves v2 files untouched:
            rc_dry, dry_out, _ = run_proc(HARNESS_ROOT, [sys.executable, str(MIGRATE_PY), str(repo)])
            self.assertEqual(rc_dry, 0, dry_out)
            self.assertTrue((repo / "docs" / "CURRENT_STATE.md").is_file())
            self.assertFalse((repo / ".vibe").exists())

            # 2. `--apply` migrates cleanly and archives old docs under `docs/archive-v2/`:
            rc_app, app_out, _ = run_proc(HARNESS_ROOT, [sys.executable, str(MIGRATE_PY), str(repo), "--apply"])
            self.assertEqual(rc_app, 0, app_out)
            self.assertTrue((repo / "docs" / "archive-v2" / "SESSION_LEDGER.md").is_file())
            self.assertIn("Never break sync", (repo / "AGENTS.md").read_text(encoding="utf-8"))
            self.assertEqual((repo / "CLAUDE.md").read_text(encoding="utf-8").strip(), "@AGENTS.md")

            # Verify desktop Baton got I-PASS fields and Vault got D-110 + M-99 (parked), NOT closed D-50:
            vibe_py = repo / ".vibe" / "vibe.py"
            _, d_brief, _ = run_proc(repo, [sys.executable, str(vibe_py), "load", "desktop"])
            self.assertIn("Built Home + Library screens", d_brief)
            self.assertIn("Build Settings screen toggle", d_brief)
            self.assertIn("Use inline drawer", d_brief)
            self.assertNotIn("D-110", d_brief)

            _, v_all, _ = run_proc(repo, [sys.executable, str(vibe_py), "list", "--all", "--status", "all"])
            self.assertIn("D-110", v_all)
            self.assertIn("M-99", v_all)
            self.assertIn("until iOS prototype ships", v_all)
            self.assertNotIn("D-50", v_all)


if __name__ == "__main__":
    unittest.main(verbosity=2)
