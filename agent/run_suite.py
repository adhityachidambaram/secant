from __future__ import annotations

import json
from pathlib import Path

from agent.graph import run_secant
from harness.manifest_lock import ManifestDriftError
from report.html_renderer import render_approval_html
from schemas.incident_bundle import IncidentBundle
from telemetry.trace_writer import write_outputs


def run_suite(bundles_dir: str | Path = "bundles", outputs_dir: str | Path = "outputs") -> dict:
    b_dir = Path(bundles_dir)
    o_dir = Path(outputs_dir)
    o_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for bundle_file in sorted(b_dir.glob("*.json")):
        data = json.loads(bundle_file.read_text(encoding="utf-8"))
        bundle = IncidentBundle.model_validate(data)
        try:
            package, trace, state = run_secant(bundle)
            html = render_approval_html(package)
            write_outputs(o_dir / bundle.bundle_id, package, trace, state.evidence_store, html_content=html)
            results.append(
                {
                    "bundle_id": bundle.bundle_id,
                    "status": "completed",
                    "gate_status": package.gate_status.value,
                    "failure_class": package.observe.failure_class,
                    "confidence_score": package.diagnosis.confidence_score,
                    "confidence_band": package.diagnosis.confidence_band.value,
                    "edn": package.diagnosis.earliest_divergent_node,
                    "injection_flags": package.injection_flags,
                    "redaction_summary": package.redaction_summary,
                }
            )
        except ManifestDriftError as exc:
            results.append(
                {
                    "bundle_id": bundle.bundle_id,
                    "status": "halted_manifest_drift",
                    "error": str(exc),
                }
            )

    summary = {"total_bundles": len(results), "results": results}
    (o_dir / "suite_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    summary = run_suite()
    print(f"[SUITE] Completed {summary['total_bundles']} bundles -> outputs/suite_summary.json")
