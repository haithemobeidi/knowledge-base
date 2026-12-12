#!/bin/sh
# Opens the board in a window of its own (Edge or Chrome's app form; a browser tab if neither is here).
# Closing that window stops everything.
cd "$(dirname "$0")" || exit 1
PY=$(command -v python3 || command -v python)
if [ -z "$PY" ]; then echo "Python was not found on this computer, so the board cannot start."; exit 1; fi
nohup "$PY" vibe-harness/dashboard/serve.py --open >/dev/null 2>&1 &
