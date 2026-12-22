$ErrorActionPreference = "Stop"

python -m pip install -r requirements.txt
python -c "from harness.manifest_lock import verify_manifest_lock; from tools.connectors import CONNECTOR_REGISTRY; verify_manifest_lock(CONNECTOR_REGISTRY); print('Manifest lock OK')"
python -m agent.run_suite
