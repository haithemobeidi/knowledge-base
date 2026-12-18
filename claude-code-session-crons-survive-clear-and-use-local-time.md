---
stack: [claude-code, llm-agents, scheduling, windows]
kind: gotcha
last_verified: 2026-12-17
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

## Each job runs late by a fixed delay of up to 30 minutes (Dec 2026)

CronCreate gives every job a fixed random delay of up to half its period, capped at 30 minutes. A daily job set for `50 16` (4:50 PM) came back with a next run of 5:20 PM, past the 5 PM cutoff it had to beat. The tool result's "Next run" shows the real time: read it, and if it lands too late, delete the job and move the cron minute earlier by the difference (`20 16` then landed on 4:50). Hourly and half-hourly jobs drift the same way, so a "9 to 5" window can fire a last run just after 5: have the prompt itself skip when it is past the cutoff.

## Jobs fire only when the session is idle, so a timed action waits behind long work (Dec 2026)

A job only fires when the session isn't busy. On Dec 17 a 4:45 PM audit and a bug hunt ran past 5 PM, so the hourly check due at 4:23 and the 5:00 pause of the support AI agent both waited. The pause landed at 5:14 because the agent had also asked instead of acting. For anything with a deadline:

- Give it its own job with a standing go written into the prompt, not a line inside another job.
- When its time comes during other work, do it first and then go back.
- Make it idempotent, so a late or doubled run is harmless: "if it's already paused, do nothing".
- A daily job's fixed delay was exactly 30 minutes on every job made that day, so `30 16` landed on 5:00 and `30 8` on 9:00.

## Related

- [[claude-in-chrome-traps]]: the browser side of the same unattended checks.
