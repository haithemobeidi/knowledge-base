"""Open / parked / closed ledger counts over time, from git history. Read-only
(git log + git show); never touches the working tree."""
import collections
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = sys.argv[1]
SINCE = sys.argv[2] if len(sys.argv) > 2 else "2026-11-17"
LEDGER = "docs/SESSION_LEDGER.md"
CLOSED = "docs/SESSION_LEDGER_CLOSED.md"


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


ITEM = re.compile(r"^- \[( |~|x|-)\] ([A-Z]+-\d+)\b(.*)$")


def parse(text):
    out = {}
    for ln in text.splitlines():
        m = ITEM.match(ln)
        if m:
            out[m.group(2)] = (m.group(1), m.group(3))
    return out


log = git("log", "--since", SINCE, "--format=%H|%ad|%s", "--date=format:%Y-%m-%d %H:%M", "--", LEDGER).strip().splitlines()
log.reverse()
print(f"{len(log)} commits touched the ledger since {SINCE}")
rows = []
for entry in log:
    h, d, s = entry.split("|", 2)
    items = parse(git("show", f"{h}:{LEDGER}"))
    c = collections.Counter(v[0] for v in items.values())
    rows.append((d, h[:8], c[" "], c["~"], c["x"] + c["-"], s, items))

# one row per day (last commit of the day) plus session wraps
seen_day = {}
for r in rows:
    seen_day[r[0][:10]] = r
print("\ndate        open parked  struck-still-in-file   (last ledger commit of the day)")
for day, r in seen_day.items():
    print(f"{day}  {r[2]:>4} {r[3]:>6}  {r[4]:>6}   {r[5][:90]}")

first, last = rows[0][6], rows[-1][6]
first_ids, last_ids = set(first), set(last)
closed_now = parse(git("show", f"HEAD:{CLOSED}"))
new_ids = last_ids - first_ids
gone = first_ids - last_ids
print(f"\nBetween {rows[0][0]} and {rows[-1][0]}:")
print(f"  IDs present at the end that were not there at the start: {len(new_ids)}")
print(f"  IDs that left the ledger file (moved to closed): {len(gone)}")
minted_closed = [i for i in closed_now if i not in first_ids and i not in last_ids]
print(f"  IDs in the closed file that were in neither snapshot (minted and closed in between, at most): {len(minted_closed)}")

was_open = {i for i, v in first.items() if v[0] == " "}
now_open = {i for i, v in last.items() if v[0] == " "}
now_parked = {i for i, v in last.items() if v[0] == "~"}
print(f"  open at start: {len(was_open)}; of those still open now: {len(was_open & now_open)}, parked now: {len(was_open & now_parked)}, closed/gone: {len(was_open - now_open - now_parked)}")
print(f"  open now: {len(now_open)}; of those new since the start: {len(now_open - first_ids)}")

# age of what is open now, by ID date in the line
ages = collections.Counter()
by_prefix = collections.Counter()
decide_parked = []
for i, (st, rest) in last.items():
    if st == " ":
        m = re.search(r"\((20\d\d-\d\d)-\d\d", rest)
        ages[m.group(1) if m else "undated"] += 1
        tag = re.search(r"→([a-z/]+)", rest)
        by_prefix[tag.group(1) if tag else "untagged"] += 1
    if st == "~" and "DECIDE:" in rest:
        decide_parked.append(i)
    if st == " " and "DECIDE:" in rest:
        by_prefix["(DECIDE, open)"] += 1
print("\nOpen now, by month the item was minted:", dict(sorted(ages.items())))
print("Open now, by who acts:", dict(by_prefix.most_common()))
print("Parked items whose title says DECIDE:", decide_parked)
