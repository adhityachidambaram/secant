#!/usr/bin/env bash
# Runs all bundles with a real LLM and commits real token totals into outputs/.
# Gemini:  export SECANT_LLM_PROVIDER=gemini SECANT_API_KEY=...
# Ollama:  export SECANT_LLM_PROVIDER=ollama SECANT_MODEL_ID=llama3.2
set -euo pipefail
python -m agent.run_suite
grep -h total_tokens outputs/*/usage.json
