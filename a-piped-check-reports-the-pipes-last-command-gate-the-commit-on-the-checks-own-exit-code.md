---
stack: [shell, bash, git, ci, process]
kind: gotcha
last_verified: 2026-12-13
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

Related: `negative-control-before-trusting-a-probe.md`, `verify-the-artifact-your-user-receives.md`.
