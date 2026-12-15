#!/bin/sh
# Opens the board in a window of its own (Edge or Chrome's app form; a browser tab if neither is here).
# Closing that window stops everything.
# The board needs Python 3.10 or newer, and uses the newest one here. Never `python3` blindly: on a Mac
# that is often the system's own 3.9, where the board opens but no change can be saved (2026-12-15).
cd "$(dirname "$0")" || exit 1
PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
PY=""
for c in python3.14 python3.13 python3.12 python3.11 python3.10 python3 python; do
  p=$(command -v "$c" 2>/dev/null) || continue
  if "$p" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then PY=$p; break; fi
done
if [ -z "$PY" ]; then
  echo "The board needs Python 3.10 or newer, and this computer has none. Install one (for example: uv python install 3.12), then open Board again."
  exit 1
fi
nohup "$PY" vibe-harness/dashboard/serve.py --open >/dev/null 2>&1 &
