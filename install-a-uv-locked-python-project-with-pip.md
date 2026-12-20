---
stack: [python, pip, uv, windows]
kind: technique
last_verified: 2026-12-20
---

# Install a uv-locked Python project with pip, every hash checked, without installing uv

**One-liner:** read `uv.lock` with `tomllib`, write requirement lines `name==version --hash=sha256:…` carrying every wheel's and the sdist's hash for the runtime packages, then `python -m venv .venv` and `pip install --require-hashes --only-binary=:all: -r requirements-locked.txt`. pip refuses any download whose hash is not listed, so the install is as exact as `uv sync`, with one tool fewer.

*LLM Hub, 2026-12-20: the server environment of Basalt 0.10.0 (a local inference engine whose release archive ships `pyproject.toml` and `uv.lock` but no environment), 10 packages, Python 3.13 on Windows. The project's own `basalt doctor` then reported "Python 3.13.5 … with the packages uv.lock pins".*

## The script

```python
import sys, tomllib
lock = tomllib.load(open(sys.argv[1], "rb"))
pkgs = {p["name"]: p for p in lock["package"]}
want = ["numpy", "jinja2", "markupsafe", "regex", "pyyaml", "tqdm", "colorama", "pillow", "pypdf", "psutil"]
lines = []
for name in want:
    p = pkgs[name]
    hashes = [w["hash"] for w in p.get("wheels", [])] + ([p["sdist"]["hash"]] if "sdist" in p else [])
    lines.append(f"{name}=={p['version']} " + " ".join(f"--hash={h}" for h in hashes))
open(sys.argv[2], "w").write("\n".join(lines) + "\n")
```

## Notes

- **Take the runtime closure only.** Start from `[project] dependencies`, follow each package's `dependencies` in the lock with their markers (`tqdm` pulls `colorama` on Windows), and leave the `[dependency-groups]` (tests) out.
- **A forgotten dependency fails loudly.** In hash-checking mode pip will not install anything unpinned, so a missing package stops the install instead of slipping in at whatever version.
- **`--only-binary=:all:`** keeps pip from building an sdist, which would run build code you have not looked at.
- Put the environment where the project looks for it (here `.venv` at the top of the tree, where `basalt serve` finds its interpreter).
