#!/usr/bin/env sh
# One command, end to end: tests, every sample bundle through the merged pipeline (team agent + Court),
# a Court demo incident with its own package, the usage declaration, and a quick benchmark with baselines.
set -e
cd "$(dirname "$0")/.."
python -m pytest -q
python -m agent.run_suite
python -m agent --bundle bundles/sample_01_upstream_schema.json --out outputs/demo_run
python -m harness.replay --trace outputs/sample_01_upstream_schema/reasoning_trace.json
python -c "from secant_court import forge; forge.build('outputs/court_demo/bundle', 7, 'real_gcp', storm=True)"
python -m secant_court run outputs/court_demo/bundle --out outputs/court_demo
python scripts/usage_declaration.py
python -m bench.baselines --n 1 --seed 11 --out outputs/bench_quick
echo "Done. Open outputs/<bundle>/approval_package.html"
