---
stack: [claude-ai, artifacts, dashboards, html, javascript, data-visualization]
kind: pattern
last_verified: 2026-12-09
---

# Hand a dashboard to another Claude account as one small self-contained HTML

**One-liner:** when the user has to publish a dashboard from a different Claude account (work vs personal), the hand-off is a file they attach in a claude.ai chat there. Make it one self-contained HTML, and make it small: encode the table data column by column with dictionary-encoded strings and rebuild the rows in a few lines of JS. 530 KB became 157 KB with identical numbers.

*Cove support analytics, Dec 9 2026. The Claude Code session published to the user's personal account; the team page had to live on the work account.*

## Why size is the risk

- The receiving chat has to publish the attached file as an artifact. If it has to retype the whole file to do that, a big file invites a truncated or "simplified" page. Aim well under 200 KB and report the size at hand-off.
- Inline everything: data, CSS, JS. Only CDN libraries the artifact CSP allows. Nothing fetched from the user's PC.
- Keep the build inputs (raw pulls, hand-reviewed JSON) local; the built HTML is the only thing that travels.

## Columnar encoding

Row objects repeat every key name and every repeated string. Store one array per field instead:

```python
def columnar(rows):
    keys = sorted({k for r in rows for k in r})
    cols = []
    for k in keys:
        vals = [r.get(k) for r in rows]
        if all(v is None or isinstance(v, (int, float)) for v in vals):
            cols.append({"k": k, "v": vals})
        else:
            d = sorted({v for v in vals if v is not None}, key=str)
            ix = {v: n for n, v in enumerate(d)}
            cols.append({"k": k, "dict": d, "v": [-1 if v is None else ix[v] for v in vals]})
    return {"n": len(rows), "cols": cols}
```

```js
DATA.rows = (c => { const rows = Array.from({length: c.n}, () => ({}));
  c.cols.forEach(col => col.v.forEach((x, i) => { rows[i][col.k] = col.dict ? (x < 0 ? null : col.dict[x]) : x; }));
  return rows; })(DATA.rows);
```

The page code never changes: it still sees row objects. Also drop fields the page doesn't read.

## Check it

- Rebuild, open it (serve the folder on 127.0.0.1 if the browser tool can't open file://), and compare the headline numbers with the previous build. They must match exactly.
- Hand off: the file path, its size, and a paste-ready prompt ("Publish the attached HTML file as an artifact exactly as it is. Don't rewrite, restyle or shorten anything, including the data inside it. Title it ...").

## Related

- [claude-in-chrome-traps.md](./claude-in-chrome-traps.md) (§5: looking at a local page)
- [categorical-palette-validate-dont-eyeball.md](./categorical-palette-validate-dont-eyeball.md)
