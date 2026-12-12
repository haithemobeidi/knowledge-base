#!/bin/sh
# Opens the live board: starts its helper on this computer (unless it is already running)
# and opens the browser on it. The helper stops by itself after four hours with no page open.
cd "$(dirname "$0")" || exit 1
PY=$(command -v python3 || command -v python)
if [ -z "$PY" ]; then echo "Python was not found on this computer, so the board cannot start."; exit 1; fi
nohup "$PY" vibe-harness/dashboard/serve.py --open >/dev/null 2>&1 &
