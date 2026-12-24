from __future__ import annotations

import argparse
import sys

from agent.graph import run_secant
from harness.manifest_lock import ManifestDriftError
from report.html_renderer import render_approval_html
from telemetry.structured_log import configure_logging
from telemetry.trace_writer import write_outputs
from tools.evidence_folder import UnreadableBundle, load_bundle


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Secant: read-only root-cause investigation that stops at a human gate")
    parser.add_argument("--bundle", required=True, help="an incident: a file or a folder, in any format (JSON, YAML, CSV, logs, git log, diffs)")
    parser.add_argument("--out", required=True, help="where to write the approval package, the trace and the evidence")
    parser.add_argument("--level", type=int, choices=(1, 2), help="1 diagnoses only, 2 also prepares a remedy for approval (default: config/budgets.yaml)")
    args = parser.parse_args(argv)
    configure_logging()
    try:
        bundle = load_bundle(args.bundle)
        package, trace, state = run_secant(bundle, level=args.level)
    except (UnreadableBundle, ManifestDriftError, ValueError) as exc:
        print(f"[SECANT] stopped: {exc}", file=sys.stderr)
        return 2
    out = write_outputs(args.out, package, trace, state.evidence_store, html_content=render_approval_html(package, state.evidence_store))
    print(f"[SECANT] bundle={bundle.bundle_id} gate={package.gate_status.value} band={package.diagnosis.confidence_band.value} out={out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
