"""Record a human decision on an approval package: approve, reject or send back, bound to the plan hash.

python -m agent.decide --package outputs/<id>/approval_package.json --decision send_back --reviewer NAME --reason TEXT --plan-hash HASH
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from agent.gate import record_decision
from schemas.approval_package import ApprovalPackage


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", required=True)
    ap.add_argument("--decision", required=True, choices=["approve", "reject", "send_back"])
    ap.add_argument("--reviewer", required=True)
    ap.add_argument("--reason", required=True)
    ap.add_argument("--plan-hash", required=True)
    a = ap.parse_args(argv)
    path = Path(a.package)
    pkg = ApprovalPackage.model_validate_json(path.read_text(encoding="utf-8"))
    rec = record_decision(pkg, a.decision, a.reviewer, a.reason, a.plan_hash)
    path.with_name("decision.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    print(json.dumps(rec, indent=2))
    return rec


if __name__ == "__main__":
    main()
