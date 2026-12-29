"""Run every bundle in a folder. One bad bundle is recorded with its reason and never stops the rest."""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from agent.graph import run_secant
from harness.manifest_lock import ManifestDriftError
from report.html_renderer import render_approval_html
from telemetry.structured_log import configure_logging
from telemetry.trace_writer import folder_name, write_outputs
from tools.evidence_folder import ALERT_FILE, load_bundle

COMPLETED, HALTED, FAILED = "completed", "halted_manifest_drift", "failed"
log = logging.getLogger("secant.suite")


def sources(folder: Path) -> list[Path]:
    """Incidents in a folder: single JSON files and full-evidence folders."""
    return [*sorted(folder.glob("*.json")), *sorted(p.parent for p in folder.glob(f"*/{ALERT_FILE}"))]


def _run_one(source: Path, outputs: Path) -> dict:
    name = source.stem
    try:
        bundle = load_bundle(source)
        name = bundle.bundle_id
        package, trace, state = run_secant(bundle)
        write_outputs(outputs / folder_name(name), package, trace, state.evidence_store, html_content=render_approval_html(package, state.evidence_store))
    except ManifestDriftError as exc:
        return dict(bundle_id=name, status=HALTED, error=str(exc))
    except Exception as exc:
        log.exception("bundle failed", extra={"incident": name})
        return dict(bundle_id=name, status=FAILED, error=f"{type(exc).__name__}: {exc}")
    return dict(bundle_id=name, status=COMPLETED, gate_status=package.gate_status.value, failure_class=package.observe.failure_class,
                confidence_score=package.diagnosis.confidence_score, confidence_band=package.diagnosis.confidence_band.value,
                verdict=(package.court or {}).get("verdict"), root=(package.court or {}).get("root"), edn=package.diagnosis.earliest_divergent_node,
                injection_flags=package.injection_flags, redaction_summary=package.redaction_summary)


def run_suite(bundles_dir: str | Path = "bundles", outputs_dir: str | Path = "outputs") -> dict:
    outputs = Path(outputs_dir)
    outputs.mkdir(parents=True, exist_ok=True)
    results = [_run_one(source, outputs) for source in sources(Path(bundles_dir))]
    summary = dict(total_bundles=len(results), failed=sum(r["status"] == FAILED for r in results), results=results)
    (outputs / "suite_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8", newline="\n")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundles", default="bundles")
    parser.add_argument("--out", default="outputs")
    args = parser.parse_args(argv)
    configure_logging()
    summary = run_suite(args.bundles, args.out)
    for r in summary["results"]:
        print(f"[SUITE] {r['bundle_id']:32} {r['status']:22} {r.get('confidence_band', '-'):7} {r.get('root') or r.get('error') or ''}")
    print(f"[SUITE] {summary['total_bundles']} bundles, {summary['failed']} failed -> {Path(args.out) / 'suite_summary.json'}")
    return 1 if summary["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
