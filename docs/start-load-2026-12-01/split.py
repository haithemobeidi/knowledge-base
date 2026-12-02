"""Split each track's assembled start-up text into what all five tracks share
and what is the track's own. Read-only: works on the dump files only."""
import pathlib
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
S = pathlib.Path(sys.argv[1])
TRACKS = ["desktop", "android", "ios", "steamos", "social"]
texts = {t: (S / f"dump-{t}.txt").read_text(encoding="utf-8") for t in TRACKS}


def blocks(text):
    """Top-level '### ' sections of the dump -> {label: body}."""
    out, cur, buf = {}, "preamble", []
    for ln in text.splitlines(keepends=True):
        if ln.startswith("### "):
            out[cur] = "".join(buf)
            cur, buf = ln.strip()[4:60], [ln]
        else:
            buf.append(ln)
    out[cur] = "".join(buf)
    return out


# 1. lines every track loads (identical text in all five dumps)
line_sets = [set(t.splitlines()) for t in texts.values()]
common = set.intersection(*line_sets)
print("== characters in lines that are identical in all five tracks' loads")
for t in TRACKS:
    lines = texts[t].splitlines()
    c = sum(len(l) + 1 for l in lines if l in common)
    print(f"   {t:8} total {len(texts[t]):>6}   shared-by-all {c:>6} ({c * 100 // len(texts[t])}%)   own {len(texts[t]) - c:>6}")

# 2. CURRENT_STATE section, split by sub-part
print("\n== CURRENT_STATE as loaded, by part")
for t in TRACKS:
    b = blocks(texts[t])
    cs = next(v for k, v in b.items() if k.startswith("docs/CURRENT_STATE"))
    parts, cur, buf = {}, "header", []
    for ln in cs.splitlines(keepends=True):
        if ln.startswith("## "):
            parts[cur] = "".join(buf)
            cur, buf = ln.strip()[3:40], [ln]
        else:
            buf.append(ln)
    parts[cur] = "".join(buf)
    tagged = sum(len(l) + 1 for l in cs.splitlines() if l.startswith("- →"))
    print(f"   {t:8} total {len(cs):>6}  " + "  ".join(f"{k[:22]}={len(v)}" for k, v in parts.items()) + f"   [track-tagged bullets: {tagged}]")

# 3. ledger section: preamble, title lines, expansions
print("\n== ledger section, by kind")
for t in TRACKS:
    b = blocks(texts[t])
    key = next(k for k in b if k.startswith("docs/SESSION_LEDGER"))
    led = b[key]
    lines = led.splitlines()
    exp = 0
    titles = 0
    pre = 0
    n_titles = 0
    n_exp = 0
    in_exp = False
    for l in lines:
        if l.startswith("▶"):
            in_exp = True
            n_exp += 1
            exp += len(l) + 1
        elif in_exp and (l.startswith("- [") or l.startswith("  ")):
            exp += len(l) + 1
        elif re.match(r"^- [A-Z]+-\d+ ", l):
            in_exp = False
            titles += len(l) + 1
            n_titles += 1
        else:
            in_exp = False
            pre += len(l) + 1
    print(f"   {t:8} total {len(led):>6}  preamble+headings {pre:>5}  {n_titles:>2} title lines {titles:>5} (avg {titles // max(n_titles, 1)})  {n_exp} expansions {exp:>5}")

# 4. spine: table vs notes
print("\n== spine section")
b = blocks(texts["desktop"])
sp = next(v for k, v in b.items() if k.startswith("ROADMAP"))
tbl = sum(len(l) + 1 for l in sp.splitlines() if l.startswith("|"))
print(f"   total {len(sp)}  table rows {tbl}  notes around it {len(sp) - tbl}")
for l in sp.splitlines():
    if l.startswith("|"):
        print(f"      {len(l):>5}  {l[:60]}")
