"""Check the saved Level 2 files and compare paired exports. No decisions are written."""
import argparse
import json
from pathlib import Path

from agent.decide import read_evidence
from agent.gate import evidence_digest, plan_hash_of, replay_obstacle
from bench.level2 import digest, run_case
from bench.scenarios import movers
from harness.replay import verify_chain
from schemas.approval_package import ApprovalPackage
from schemas.reasoning_trace import ReasoningTrace
from secant_court.verify import verify


def check_reports(root):
    rows = json.loads((root / "results.json").read_text(encoding="utf-8"))["rows"]
    if not rows or len({r["case"] for r in rows}) != len(rows):
        raise ValueError("Empty or duplicate case list")
    for row in rows:
        folder = root / "reports" / row["case"]
        path = folder / "approval_package.json"
        package = ApprovalPackage.model_validate_json(path.read_bytes())
        trace = ReasoningTrace.model_validate_json((folder / "reasoning_trace.json").read_bytes())
        verify_chain(trace)
        if not (package.bundle_id == trace.bundle_id == row["case"] and package.scope_level == 2
                and package.plan_hash == plan_hash_of(package) and package.evidence_digest == evidence_digest(read_evidence(path))
                and (replay_obstacle(package) is not None) == row["blocked"]
                and trace.usage.model_dump() == json.loads((folder / "usage.json").read_bytes())):
            raise ValueError(f"Package, trace or evidence mismatch in {folder}")
    print(f"Verified {len(rows)} packages, evidence stores, traces and usage records")


def paired(out):
    # Each export is generated separately. The reviewer never changes either.
    out.mkdir(parents=True, exist_ok=False)
    for family in ("bad_edit+legit_edit", "timeout+legit_edit", "wrong_unit+legit_edit"):
        case = out / family
        before, after = case / "before", case / "after"
        movers.build(before, 20270426, family)
        report = case / "report"
        unchanged = run_case(before, report)
        package = json.loads((report / "approval_package.json").read_bytes())
        checks = package["court"]["verification"]
        movers.build(after, 20270426, family, fixed=True)
        fingerprints = digest(case)
        pair = dict(before=verify(before, checks), after=verify(after, checks))
        if not unchanged or fingerprints != digest(case):
            raise ValueError("An input changed")
        (case / "verification.json").write_text(json.dumps(pair, indent=2), encoding="utf-8")
        print(family, pair["before"]["status"], pair["after"]["status"])
        if pair["before"]["status"] != "NOT_FIXED" or pair["after"]["status"] == "NOT_FIXED":
            raise ValueError(f"Unexpected verification outcome in {family}")
        if pair["after"]["status"] == "CANNOT_TELL":
            print("Unresolved. Review the outstanding checks in", case / "verification.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("level2"))
    parser.add_argument("--paired", type=Path)
    args = parser.parse_args()
    check_reports(args.root)
    if args.paired:
        paired(args.paired)
