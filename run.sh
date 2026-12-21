#!/usr/bin/env bash
set -euo pipefail

python -m pytest -v
python -m agent.run_suite
python -m harness.replay --trace outputs/sample_01_upstream_schema/reasoning_trace.json
