#!/usr/bin/env sh
# Everything once: the tests, every sample incident, the usage declaration, a trace read back, and a small benchmark on new incidents.
# About ten minutes on a laptop. The benchmark fails the run when a settled answer is wrong or a true cause was cleared.
set -e
cd "$(dirname "$0")/.."
PY="${PYTHON:-python}"
"$PY" -m pytest -q
"$PY" -m agent.run_suite
"$PY" scripts/usage_declaration.py
"$PY" -m harness.replay --trace outputs/sample_01_upstream_schema/reasoning_trace.json
"$PY" -m bench.suite build --out runs/smoke --seed "${SEED:-11}" --n 1 --groups classes,two_faults,legitimate_changes,hostile,false_alarms
"$PY" -m bench.suite score --incidents runs/smoke --out runs/smoke.json --final --strict
echo "Done. Open outputs/<incident>/approval_package.html, or run: $PY -m demo.live"
