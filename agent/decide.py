"""Record a human decision on an approval package: approve, reject or send back, bound to the plan hash.

python -m agent.decide --package outputs/<id>/approval_package.json --decision send_back --reviewer NAME --reason TEXT --plan-hash HASH
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from agent.gate import StalePlan, evidence_digest, record_decision
from schemas.approval_package import ApprovalPackage
from schemas.evidence import EvidenceRecord
from schemas.problems import in_one_line
from telemetry.trace_writer import write_atomic

HISTORY = "decisions.jsonl"


def save_decision(path: Path, decision: str, reviewer: str, reason: str, plan_hash: str) -> dict:
    """Check the decision against the package on disk, then write it as the latest and add it to the history."""
    pkg = ApprovalPackage.model_validate_json(path.read_text(encoding="utf-8"))
    if pkg.evidence_digest and pkg.evidence_digest != evidence_digest(read_evidence(path)):
        raise StalePlan("the evidence behind this package changed after it was written; run the investigation again")
    rec = record_decision(pkg, decision, reviewer, reason, plan_hash)
    with path.with_name(HISTORY).open("a", encoding="utf-8") as history:
        history.write(json.dumps(rec) + "\n")
    write_atomic(path.with_name("decision.json"), json.dumps(rec, indent=2))
    return rec


def read_evidence(path: Path) -> dict[str, EvidenceRecord]:
    """The evidence store written beside a package."""
    store = path.with_name("evidence_store.json")
    records = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
    return {k: EvidenceRecord.model_validate(v) for k, v in records.items()}


def past_decisions(path: Path) -> list[dict]:
    history = path.with_name(HISTORY)
    return [json.loads(line) for line in history.read_text(encoding="utf-8").splitlines() if line.strip()] if history.exists() else []


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", required=True)
    ap.add_argument("--decision", required=True, choices=["approve", "reject", "send_back"])
    ap.add_argument("--reviewer", required=True)
    ap.add_argument("--reason", required=True)
    ap.add_argument("--plan-hash", required=True)
    a = ap.parse_args(argv)
    try:
        rec = save_decision(Path(a.package), a.decision, a.reviewer, a.reason, a.plan_hash)
    except ValidationError as exc:
        print(f"[SECANT] refused: {a.package} is not a package that Secant wrote: {in_one_line(exc)}", file=sys.stderr)
        return 2
    except (StalePlan, OSError, ValueError) as exc:
        print(f"[SECANT] refused: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(rec, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
