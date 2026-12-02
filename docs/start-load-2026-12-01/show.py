import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d = json.load(open(sys.argv[1], encoding="utf-8", errors="replace"))
for p in d["payloads"]:
    print(f"\n== {p['key']}  total {p['total_chars']}  limit {p['limit_chars']}")
    for s in p["sections"]:
        print(f"   {s['chars']:>6}  {s['label'][:110]}")
