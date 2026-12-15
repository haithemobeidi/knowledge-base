#!/usr/bin/env python3
"""
Automated integration & negative-control test suite for vibe-harness (Pause A).

Every safety guard and recovery check is made to FAIL (RED) on purpose before
verifying the clean (GREEN) path.
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

HARNESS_VIBE_DIR = pathlib.Path(__file__).resolve().parent.parent / "project" / ".vibe"
VIBE_PY = HARNESS_VIBE_DIR / "vibe.py"


def run_cmd(cwd: pathlib.Path, *args: str) -> tuple[int, str, str]:
    proc = subprocess.run(
        list(args), cwd=str(cwd), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=30,
    )
    return proc.returncode, proc.stdout, proc.stderr


def vibe(repo: pathlib.Path, *args: str) -> tuple[int, str, str]:
    return run_cmd(repo, sys.executable, str(VIBE_PY), "--root", str(repo), *args)


def find_old_python() -> str:
    """An interpreter older than 3.10 on this machine, if any (a Mac's /usr/bin/python3 is 3.9)."""
    import shutil
    for cand in ("/usr/bin/python3", shutil.which("python3.9") or ""):
        if cand and pathlib.Path(cand).is_file():
            r = subprocess.run([cand, "-c", "import sys; print(sys.version_info < (3, 10))"], capture_output=True, text=True)
            if r.stdout.strip() == "True":
                return cand
    return ""


OLD_PYTHON = find_old_python()


def init_git_repo(repo: pathlib.Path) -> None:
    run_cmd(repo, "git", "init", "-b", "main")
    run_cmd(repo, "git", "config", "user.email", "test@example.com")
    run_cmd(repo, "git", "config", "user.name", "Tester")


class TestVibeEngine(unittest.TestCase):
    def test_01_single_track_no_decide_hijack_and_blocker_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)
            init_git_repo(repo)
            (repo / "package.json").write_text('{"name": "demo", "version": "1.4.2"}\n', encoding="utf-8")
            run_cmd(repo, "git", "add", "package.json")
            run_cmd(repo, "git", "commit", "-m", "initial")
            run_cmd(repo, "git", "tag", "v1.4.2")

            rc, out, _ = vibe(repo, "init", "--name", "DemoApp")
            self.assertEqual(rc, 0, out)

            # Defer an unrelated DECIDE item (the D-110 scenario!) + a parked item:
            rc, out, _ = vibe(repo, "defer", "DECIDE: Should we add dark-mode marketing emails?", "--id", "V-110")
            self.assertEqual(rc, 0)
            rc, out, _ = vibe(repo, "defer", "Migrate analytics table", "--until", "v2 launch")
            self.assertEqual(rc, 0)

            # Save active Baton on a completely different thread (Redesign mock):
            rc, _, _ = vibe(
                repo, "save",
                "--goal", "Redesign Mock v2",
                "--did", "Built Home screen mock",
                "--next", "Build Settings screen mock",
                "--if-fails", "Use single-column fallback",
                "--context", "User chose Variant B sidebar",
                "--files", "prototypes/mock.html",
            )
            self.assertEqual(rc, 0)

            # Start session -> MUST load Baton + live version, MUST NOT mention V-110!
            rc, start_out, _ = vibe(repo, "start", "--no-fetch")
            self.assertEqual(rc, 0)
            self.assertIn("Redesign Mock v2", start_out)
            self.assertIn("package.json=1.4.2", start_out)
            self.assertIn("tag=v1.4.2", start_out)
            self.assertIn("User chose Variant B sidebar", start_out)
            self.assertNotIn("V-110", start_out, "Unrelated DECIDE item hijacked session start!")
            self.assertLess(len(start_out), 2500, "Startup brief exceeded compact size target!")

            # Querying `vibe list` explicitly DOES show V-110 under DECIDE Calls:
            rc, list_out, _ = vibe(repo, "list")
            self.assertEqual(rc, 0)
            self.assertIn("DECIDE Calls", list_out)
            self.assertIn("V-110", list_out)

            # Attaching an explicit --blocker DOES show on Baton until marked `done`:
            rc, def_out, _ = vibe(repo, "defer", "Confirm icon license", "--id", "V-200", "--blocker")
            self.assertEqual(rc, 0)
            _, start_with_blk, _ = vibe(repo, "start", "--no-fetch")
            self.assertIn("V-200", start_with_blk)

            vibe(repo, "done", "v-200", "--reason", "MIT confirmed")
            _, start_after_done, _ = vibe(repo, "start", "--no-fetch")
            self.assertNotIn("V-200", start_after_done)

    def test_02_five_track_isolation_unwrapped_recovery_pings_and_compaction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)
            init_git_repo(repo)
            for folder in ("apps/desktop", "platforms/android", "platforms/ios", "platforms/steamos", "marketing", "apps/server"):
                (repo / folder).mkdir(parents=True, exist_ok=True)
            (repo / "apps/desktop/package.json").write_text('{"version": "1.9.0"}\n', encoding="utf-8")
            run_cmd(repo, "git", "add", ".")
            run_cmd(repo, "git", "commit", "-m", "init 5-track layout")

            tracks_spec = (
                "desktop:D:apps/desktop/,android:M:platforms/android/,"
                "ios:I:platforms/ios/,steamos:ST:platforms/steamos/,social:SO:marketing/"
            )
            rc, _, _ = vibe(repo, "init", "--name", "CheckpointSim", "--tracks", tracks_spec)
            self.assertEqual(rc, 0)

            # Desktop Pause-Point: save Baton AND commit code + baton together in ONE commit:
            (repo / "apps/desktop/App.tsx").write_text("export const v = 1;\n", encoding="utf-8")
            vibe(repo, "save", "--track", "desktop", "--goal", "Desktop 2.0 Port", "--did", "Pause A", "--next", "Pause B")
            run_cmd(repo, "git", "add", "apps/desktop/App.tsx", ".vibe/config.json", ".vibe/.gitignore", ".vibe/batons/desktop.json")
            run_cmd(repo, "git", "commit", "-m", "Pause A (desktop): initial port")

            # Verify ZERO false-positive unwrapped commits when code + baton committed together!
            rc, d_load, _ = vibe(repo, "load", "desktop", "--session-id", "sess-desk")
            self.assertEqual(rc, 0)
            self.assertNotIn("UNWRAPPED WORK DETECTED", d_load)

            # Now simulate window closing after 2 code commits WITHOUT updating desktop.json:
            (repo / "apps/desktop/App.tsx").write_text("export const v = 2;\n", encoding="utf-8")
            run_cmd(repo, "git", "add", "apps/desktop/App.tsx")
            run_cmd(repo, "git", "commit", "-m", "Ship 1.9.1 hotfix")
            (repo / "apps/desktop/Changelog.tsx").write_text("export const log = true;\n", encoding="utf-8")
            run_cmd(repo, "git", "add", "apps/desktop/Changelog.tsx")
            run_cmd(repo, "git", "commit", "-m", "Add in-app changelog modal")

            # Multi-track start flags desktop's 2 unwrapped commits, while android has none:
            _, m_start, _ = vibe(repo, "start", "--no-fetch")
            self.assertIn("2 unwrapped commit(s)", m_start)

            _, d_load_uw, _ = vibe(repo, "load", "desktop", "--session-id", "sess-desk")
            self.assertTrue(d_load_uw.startswith("🚨 **UNWRAPPED WORK DETECTED ON `desktop` (2 commit(s)"), d_load_uw)
            self.assertIn("Add in-app changelog modal", d_load_uw)

            # Cross-track ping + concurrent dirty file isolation + session-id compaction isolation:
            vibe(repo, "ping", "android", "Server /v2/sync added device_tz", "--from", "desktop")
            (repo / "platforms/android/Main.kt").write_text("val dirty = true\n", encoding="utf-8")

            _, a_load, _ = vibe(repo, "load", "android", "--session-id", "sess-and")
            self.assertIn("CROSS-TRACK INBOX (1 ping(s) waiting for `android`)", a_load)
            self.assertIn("device_tz", a_load)
            self.assertIn("platforms/android/Main.kt", a_load)
            self.assertNotIn(".vibe/batons/ios.json", a_load)
            self.assertNotIn("UNWRAPPED WORK DETECTED", a_load)

            # Desktop's view ignores Android's dirty file AND other tracks' baton files:
            _, d_load_clean, _ = vibe(repo, "load", "desktop", "--session-id", "sess-desk")
            self.assertIn("clean _(5 file(s) in other tracks ignored)_", d_load_clean)

            # Compaction for `sess-desk` restores DESKTOP (even though `sess-and` ran more recently!):
            _, cmp_desk, _ = vibe(repo, "compact", "--session-id", "sess-desk")
            self.assertIn("Compacted Context Restored — `desktop`", cmp_desk)
            self.assertIn("Desktop 2.0 Port", cmp_desk)

            # Acking pings clears Android's inbox:
            vibe(repo, "save", "--track", "android", "--goal", "Sync DTO", "--next", "Test DTO", "--ack-pings")
            _, a_load_after, _ = vibe(repo, "load", "android")
            self.assertNotIn("CROSS-TRACK INBOX", a_load_after)

            # Finish thread clears ephemeral context & surfaces Vault:
            vibe(repo, "defer", "--track", "desktop", "DECIDE: Custom titlebar buttons?", "--id", "D-110")
            _, fin_out, _ = vibe(repo, "finish", "--track", "desktop", "--summary", "Desktop 2.0 Port shipped")
            self.assertIn("Completed thread", fin_out)
            self.assertIn("D-110", fin_out)

    def test_03_safety_guards_fail_red_then_pass_green(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)
            init_git_repo(repo)
            (repo / "docs").mkdir()
            (repo / "src").mkdir()
            (repo / "docs/CODEBASE_INDEX.md").write_text(
                "# Codebase Index\n\n| Path | Description |\n|---|---|\n| `src/old.ts` | Legacy file |\n",
                encoding="utf-8",
            )
            (repo / "src/old.ts").write_text("export const x = 1;\n", encoding="utf-8")
            run_cmd(repo, "git", "add", ".")
            run_cmd(repo, "git", "commit", "-m", "seed")

            # Configure with a check_command that checks a marker file:
            check_py = "python -c \"import pathlib,sys; sys.exit(0 if pathlib.Path('check_ok').exists() else 1)\""
            vibe(repo, "init", "--check-cmd", check_py)
            cfg_path = repo / ".vibe/config.json"
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            cfg["file_caps"]["twin_exempt"] = ["routes.js"]
            cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")

            vibe(repo, "start", "--no-fetch")
            vibe(repo, "save", "--goal", "Auth", "--did", "Built login", "--next", "Add MFA",
                 "--if-fails", "Ship TOTP alone", "--confirm", "MFA sits behind the login form")

            # 1. RED: Failing check_command + leaked secret + >800-line file + unindexed file + phantom row!
            fake_key = "sk_live_" + "A1b2C3d4E5f6G7h8I9j0K1l2"
            (repo / "src/leak.ts").write_text(f'const k = "{fake_key}";\n' * 1 + ("// line\n" * 805), encoding="utf-8")
            (repo / "src/old.ts").unlink()

            rc, end_red, _ = vibe(repo, "end")
            self.assertNotEqual(rc, 0, "vibe end should have failed RED on all 4 guards!")
            self.assertIn("check FAILED", end_red)
            self.assertIn("SECRETS DETECTED", end_red)
            self.assertIn("HARD CAP", end_red)
            self.assertIn("UNINDEXED FILES", end_red)
            self.assertIn("PHANTOM INDEX ROWS", end_red)

            # 2. Fix all 4 issues -> GREEN, plus verify receipt reuse & invalidation!
            (repo / "check_ok").write_text("ok\n", encoding="utf-8")
            (repo / "src/leak.ts").write_text('const k = "your_api_key_placeholder";\n', encoding="utf-8")
            (repo / "docs/CODEBASE_INDEX.md").write_text(
                "# Codebase Index\n\n| Path | Description |\n|---|---|\n"
                "| `src/leak.ts` | Placeholder config |\n| `check_ok` | Build marker |\n",
                encoding="utf-8",
            )

            rc_chk, chk_out, _ = vibe(repo, "check")
            self.assertEqual(rc_chk, 0, chk_out)
            self.assertIn("check passed", chk_out)

            rc_end, end_green, _ = vibe(repo, "end")
            self.assertEqual(rc_end, 0, end_green)
            self.assertIn("verified green via receipt", end_green)

            # 3. Unknown flag MUST fail (no silent flag swallowing):
            rc_bad, _, _ = vibe(repo, "defer", "task", "--unknown-flag")
            self.assertNotEqual(rc_bad, 0)

            # 4. Forbidden `claude/*` worktree branch MUST fail start RED:
            run_cmd(repo, "git", "checkout", "-b", "claude/worktree-test")
            rc_br, br_out, _ = vibe(repo, "start", "--no-fetch")
            self.assertNotEqual(rc_br, 0)
            self.assertIn("BRANCH/WORKTREE GUARD TRIPPED", br_out)

    def test_04_an_index_row_for_a_git_ignored_file_is_not_a_phantom(self) -> None:
        # Found on a Mac, 2026-12-15: Checkpoint indexes platforms/android/local.properties (each machine's
        # own SDK path, ignored by git), which exists only where the Android SDK is installed.
        sys.path.insert(0, str(HARNESS_VIBE_DIR))
        import core
        import guards
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)
            init_git_repo(repo)
            (repo / "docs").mkdir()
            (repo / "src").mkdir()
            (repo / ".gitignore").write_text("local.properties\n", encoding="utf-8")
            (repo / "src/gone.ts").write_text("export const x = 1;\n", encoding="utf-8")
            (repo / "docs/CODEBASE_INDEX.md").write_text(
                "# Codebase Index\n\n| Path | Description |\n|---|---|\n"
                "| `local.properties` | This machine's SDK path, ignored by git |\n"
                "| `src/gone.ts` | A real file, deleted below |\n",
                encoding="utf-8",
            )
            run_cmd(repo, "git", "add", ".")
            run_cmd(repo, "git", "commit", "-m", "seed")
            vibe(repo, "init")
            (repo / "src/gone.ts").unlink()
            ok, lines = guards.check_codebase_index(repo, core.load_config(repo)[0])
            out = "\n".join(lines)
            self.assertFalse(ok, out)
            self.assertIn("src/gone.ts", out)  # the negative control: a deleted file is still a phantom
            self.assertNotIn("local.properties", out)

    @unittest.skipUnless(OLD_PYTHON, "no Python older than 3.10 on this machine")
    def test_05_an_older_python_is_told_plainly(self) -> None:
        # A Mac's own python3 is 3.9: the engine used to fail deep inside a write (2026-12-15).
        with tempfile.TemporaryDirectory() as tmp:
            rc, _, err = run_cmd(pathlib.Path(tmp), OLD_PYTHON, str(VIBE_PY), "--root", tmp, "status")
            self.assertNotEqual(rc, 0)
            self.assertIn("needs Python 3.10 or newer", err)


if __name__ == "__main__":
    unittest.main(verbosity=2)
