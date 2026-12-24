#!/usr/bin/env bash
# One command from a fresh checkout to a checked installation, in a virtual environment of its own (.venv).
set -euo pipefail
cd "$(dirname "$0")"
"${PYTHON:-python3}" -m venv .venv
PY=.venv/bin/python
[ -x "$PY" ] || PY=.venv/Scripts/python.exe
"$PY" -m pip install --quiet --upgrade pip
"$PY" -m pip install --quiet -r requirements-dev.txt
"$PY" scripts/check_setup.py
echo "Next:  $PY -m demo.live     (a small shop, a broken day, and the console at http://127.0.0.1:8460)"
