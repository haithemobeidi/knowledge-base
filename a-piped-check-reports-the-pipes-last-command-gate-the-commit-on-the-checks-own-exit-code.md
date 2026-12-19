---
stack: [shell, bash, powershell, node, git, ci, process]
kind: gotcha
last_verified: 2026-12-18
---

# A check piped into grep reports grep's exit code: gate the commit on the check's own

**One-liner:** `pnpm check 2>&1 | grep -E "error|passed" ; git commit ...` committed a build whose check had failed. The pipeline's status was grep's, the `;` ignored even that, and the failing line scrolled past as text. Run the check into a file, read its exit code, and commit only on zero.

*Found 2026-12-13 (Playmoir, desktop): a commit landed with the project's boundary guard red, and the next commit had to fix it. Since then every commit in that project is gated as below.*

## The mechanism

- A pipeline's exit status is its **last** command's. `check | grep pattern` is "did grep find the pattern", which is true for a failure line as readily as for a pass line.
- `;` runs the next command whatever happened. `a ; git commit` commits after a failed `a`.
- Filtering the output to keep it short removes the very line that says what failed, or leaves it in a wall of text nobody reads. A line you `echo` yourself ("check done") is not evidence of anything.

## The fix

```bash
pnpm check > /tmp/check.out 2>&1; rc=$?
echo "check exit: $rc"; tail -5 /tmp/check.out
[ "$rc" -eq 0 ] && git commit -q -F msg.txt -- path/a path/b
```

Or `set -o pipefail` and `&&` between every step. Either way the thing that decides is the check's exit code, read by the shell, and the output is kept whole in a file for when it is not zero.

## Why it matters more for an agent

An agent chains commands to save round trips and trims output to save context, which are exactly the two moves that hide a failure. The commit message then says "check passed" because the agent saw a line containing "passed". Treat "I ran the check" and "the check's exit code was 0" as different claims, and only report the second.

## A cut pipeline also skips the script's cleanup

`node check.mjs | Select-Object -First 6` (PowerShell) ends the pipeline once six lines are read, and the script dies where it stands: its `finally` never runs. `process.exit()` inside a `try` does the same from the inside. Found 2026-12-18, when each left a headless browser's scratch profile on disk after a run whose visible lines all looked clean (why the profile matters: `headless-edge-scratch-profile-syncs-your-account.md`). The script never said anything was wrong, because it never reached the line that would have.

- Capture first, trim after: `$o = node check.mjs 2>&1; $o | Select-Object -First 6`. The script runs to its end whatever you choose to show.
- Leave a script by falling off the end or by throwing (and catching the throw you expect), never by `process.exit()` in code that owns something to release.
- After a run that owns a resource, check the resource and not the script's word: is the folder gone, is the process still listed.
Related: `negative-control-before-trusting-a-probe.md`, `verify-the-artifact-your-user-receives.md`.
