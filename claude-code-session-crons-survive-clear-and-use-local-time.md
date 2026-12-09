---
stack: [claude-code, llm-agents, scheduling, windows]
kind: gotcha
last_verified: 2026-12-09
---

# Claude Code session crons survive /clear and run on the machine's local time

**One-liner:** jobs made with CronCreate keep firing after `/clear`, so a new session that schedules its checks again runs everything twice; run CronList first. Their hours are the machine's local time zone, even when Git Bash's `date` prints GMT, so read the "next run" the tool returns before trusting the hours.

Found on a support copilot that ran a 30-minute ticket check and an hourly queue check every workday (Dec 4 to Dec 9, 2026).

## Crons outlive /clear

On Dec 8 the previous session's two recurring jobs kept firing after `/clear`, and the new session created its own pair, so every check ran twice until the duplicates were deleted. The next day's session ran CronList first, found the previous pair still scheduled, and used them instead of adding more.

- At session start: CronList before CronCreate.
- At the end of the day's work: CronDelete the jobs, or note in the handoff that they are still live.
- Jobs still end with the Claude process itself; only `/clear` keeps them.

## Hours are local time

On Windows, Git Bash's `date` printed GMT while CronCreate read `9-16` as Eastern, the machine's zone: the tool's returned "next run 10:41am" matched Eastern. Trust that returned time, not the shell's clock.

## Related

- [[claude-in-chrome-traps]]: the browser side of the same unattended checks.
