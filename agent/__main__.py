from __future__ import annotations

import argparse
import json
from pathlib import Path

from agent.graph import run_secant
from report.html_renderer import render_approval_html
from schemas.incident_bundle import IncidentBundle
from telemetry.trace_writer import write_outputs


def main() -> None:
    parser = argparse.ArgumentParser(description="Secant Read-Only RCA Agent")
    parser.add_argument("--bundle", required=True, help="Path to incident bundle JSON")
    parser.add_argument("--out", required=True, help="Output directory")
    args = parser.parse_args()

    bundle_data = json.loads(Path(args.bundle).read_text(encoding="utf-8"))
    bundle = IncidentBundle.model_validate(bundle_data)
    package, trace, state = run_secant(bundle)
    html = render_approval_html(package)
    out_dir = write_outputs(args.out, package, trace, state.evidence_store, html_content=html)
    print(f"[SECANT] bundle={bundle.bundle_id} gate={package.gate_status.value} out={out_dir}")


if __name__ == "__main__":
    main()
