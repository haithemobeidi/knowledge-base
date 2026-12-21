---
stack: [process, research, grep, shell]
kind: gotcha
last_verified: 2026-12-20
---

# Limit lines when reading, never when asking whether something exists: a `| head` on a lookup hid the one file that mattered

**One-liner:** `grep -l ... | head -8` answered "has this been decided?" with eight file names and cut the ninth, the decisions log, where the question had been ruled the day before; the research was paid for twice and the first answer treated a settled choice as open.

## What happened

The owner asked a naming question about an account. Before answering, the session looked for prior work with a recursive `grep -l` for the topic's words, piped through `head -8` to keep the output short. Eight documents came back, none of them the decisions log. So a research subagent was sent out, a findings file was written, and the owner got a careful answer that began "a separate account made for the business is the cleaner choice".

That choice had been made and recorded the day before, with its own research file. The log matched the search; it was simply the ninth line. It surfaced an hour later when an unrelated `tail` of the same log happened to show it.

The cost: one duplicated research run, an answer that argued a point already settled, and a correction owed to the owner ("you had already decided this yesterday, and I did not find it").

## The rule

Two different questions look alike in a shell:

- **"Show me some of this"** (a long file, a log, a diff): limit freely. Missing lines are visible as missing.
- **"Does this exist?" / "Has this been decided?" / "Is anything else affected?"**: never limit. A truncated list reads as a complete one, and absence is the answer you are about to act on.

For an existence question, ask it in a form whose answer cannot be cut:

- count first (`grep -c`, or `| wc -l`), then read;
- or search the authoritative place by itself, with no limit (`grep -n "<the topic's nouns>" DECISIONS.md`), before searching everywhere;
- or limit the width of each line (`cut -c1-200`), never the number of lines.

And when a project keeps a decisions log, **search it by the topic's nouns before researching anything**. It is the one file where a hit changes the task from "find out" to "apply".

## Related

- [a-piped-check-reports-the-pipes-last-command-gate-the-commit-on-the-checks-own-exit-code.md](./a-piped-check-reports-the-pipes-last-command-gate-the-commit-on-the-checks-own-exit-code.md): the same family, a pipe that changes what a command's result means.
- [fetched-quotes-can-be-invented-grep-the-raw-page.md](./fetched-quotes-can-be-invented-grep-the-raw-page.md): the other way research goes wrong after the lookup.
