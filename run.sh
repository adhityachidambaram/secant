#!/usr/bin/env bash
# The same as scripts/run_all.sh, with the virtual environment that setup.sh made.
set -euo pipefail
cd "$(dirname "$0")"
for py in .venv/bin/python .venv/Scripts/python.exe; do [ -x "$py" ] && export PYTHON="$PWD/$py" && break; done
sh scripts/run_all.sh
