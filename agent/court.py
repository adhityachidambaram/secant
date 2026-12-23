"""Bridge from the team pipeline to the Court (secant_court). The Court names a cause only when a code test supports it."""
from __future__ import annotations

import tempfile
from pathlib import Path

from schemas.incident_bundle import IncidentBundle
from tools.adapter import to_court_folder


def run_court(bundle: IncidentBundle, folder: str | Path | None = None) -> tuple[dict, dict, Path]:
    """Run the Court on a bundle. folder: a ready Court bundle folder (with snapshot.duckdb) if the organisers give one;
    otherwise the team bundle is adapted, and tests that need data the bundle lacks stay NOT_TESTABLE."""
    from secant_court import court  # imported here so the rest of the pipeline loads without duckdb
    folder = folder or bundle.court_folder
    if folder is None:
        tmp = Path(tempfile.mkdtemp(prefix="secant_court_"))
        folder = to_court_folder(bundle, tmp)
    pkg = court.investigate(Path(folder))
    return summarize(pkg), pkg, Path(folder)


def remediation(folder: Path, pkg: dict) -> dict:
    """Level 2: the Court's proposed fix, validated on a read-only copy; labelled PROPOSED_NOT_APPLIED."""
    from secant_court import remedy
    return remedy.recommend(folder, pkg)


def summarize(pkg: dict) -> dict:
    """The fields the approval package needs from the Court, nothing else."""
    keep = ("verdict", "root", "confidence", "band", "calibrated_p", "outcome", "why", "missing_evidence", "closure",
            "reference", "replay_scope", "severity", "injection_flags", "secrets_masked", "run")
    out = {k: pkg.get(k) for k in keep if k in pkg}
    out["suspects"] = {k: dict(verdict=v.get("verdict"), tests={t: r[0] for t, r in v.get("tests", {}).items()})
                       for k, v in (pkg.get("suspects") or {}).items()}
    return out
