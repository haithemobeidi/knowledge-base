"""Byte size of each '## ' section of a markdown file. Read-only."""
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for path in sys.argv[1:]:
    raw = pathlib.Path(path).read_bytes()
    text = raw.decode("utf-8")
    print(f"\n{path}\n  total {len(raw)} bytes, {len(text)} chars, {text.count(chr(10))} lines")
    cur, size, rows = "(top)", 0, []
    for ln in text.splitlines(keepends=True):
        if ln.startswith("## "):
            rows.append((cur, size))
            cur, size = ln.strip()[3:70], 0
        size += len(ln.encode("utf-8"))
    rows.append((cur, size))
    for name, n in rows:
        print(f"  {n:>6}  {name}")
