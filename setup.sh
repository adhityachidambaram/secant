#!/usr/bin/env bash
# One command from a fresh checkout to a checked installation, in a virtual environment of its own (.venv).
set -euo pipefail
cd "$(dirname "$0")"
"${PYTHON:-python3}" -m venv .venv
PY=.venv/bin/python
[ -x "$PY" ] || PY=.venv/Scripts/python.exe
echo "Fetching the packages. On a slow connection this takes a few minutes."
"$PY" -m pip install --quiet --disable-pip-version-check --timeout 60 --retries 10 -r requirements.txt || {
  echo "The packages could not be fetched. If the message above says 'from versions: none', pypi.org did not answer in time: run this script again. What it already has is not fetched twice."
  exit 1
}
"$PY" scripts/check_setup.py
echo "Next:  $PY -m demo.live     (a small shop, a broken day, and the console at http://127.0.0.1:8460)"
echo "Tests: $PY -m pip install -r requirements-dev.txt, then $PY -m pytest -q"
