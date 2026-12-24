"""Does this installation work? Each part is used once, in a few seconds, and says what to do when it does not work.

python scripts/check_setup.py"""
from __future__ import annotations

import logging
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def python_version() -> str:
    if sys.version_info < (3, 13):
        raise RuntimeError(f"Secant needs Python 3.13 or newer, this is {sys.version.split()[0]}")
    return sys.version.split()[0]


def read_only_tools() -> str:
    from harness.manifest_lock import verify_manifest_lock
    from tools.connectors import CONNECTOR_REGISTRY
    verify_manifest_lock(CONNECTOR_REGISTRY)
    return f"{len(CONNECTOR_REGISTRY)} tools, unchanged since they were reviewed"


def an_investigation() -> str:
    from agent.graph import run_secant
    from harness.replay import verify_chain
    from tools.evidence_folder import load_bundle
    package, trace, _ = run_secant(load_bundle(ROOT / "bundles" / "full_02_schema_change"))
    verify_chain(trace)
    if package.gate_status.value != "pending_human_approval" or not package.court or not package.court.get("root"):
        raise RuntimeError("the sample incident was not explained")
    return f"{package.court['root']} named, {package.diagnosis.confidence_band.value}, stopped at {package.gate_status.value}"


def the_service() -> str:
    from fastapi.testclient import TestClient

    from service.app import create_app
    from service.settings import Settings
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder, TestClient(create_app(Settings(data=Path(folder))), base_url="http://localhost") as browser:
        page, health = browser.get("/"), browser.get("/api/health")
        if page.status_code != 200 or health.status_code != 200:
            raise RuntimeError(f"the console answered {page.status_code}, its health check {health.status_code}")
    return "the console and its health check answer"


def git() -> str:
    """Only needed to read a project's history, so its absence is reported and nothing else fails."""
    if not (found := shutil.which("git")):
        return "not found: Secant can still read evidence folders, but not a project's Git history"
    return subprocess.run([found, "--version"], capture_output=True, text=True, timeout=20, check=True).stdout.strip()


CHECKS: dict[str, Callable[[], str]] = {"Python": python_version, "Read-only tools": read_only_tools, "An investigation": an_investigation, "The service": the_service, "Git": git}


def main() -> int:
    logging.disable(logging.CRITICAL)
    broken = 0
    for name, check in CHECKS.items():
        try:
            print(f"  ok      {name}: {check()}", flush=True)
        except Exception as exc:
            broken += 1
            what = f"{exc}. Run setup.ps1 or setup.sh, then use the Python in .venv" if isinstance(exc, ModuleNotFoundError) else exc
            print(f"  BROKEN  {name}: {type(exc).__name__}: {what}", flush=True)
    print("Ready." if not broken else f"{broken} of {len(CHECKS)} checks failed.")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
