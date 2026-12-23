"""The human gate. Records approve, reject or send back, bound to the plan hash. There is no 'applied' state."""
from __future__ import annotations

import json
import time
from pathlib import Path

DECISIONS = ("approve", "reject", "send_back")


class StalePlan(Exception):
    pass


def decide(package_file: Path, decision: str, name: str, reason: str, plan_hash: str) -> dict:
    if decision not in DECISIONS:
        raise ValueError(f"decision must be one of {DECISIONS}")
    pkg = json.loads(Path(package_file).read_text())
    current = (pkg.get("recommendation") or {}).get("plan_hash")
    if plan_hash != current:
        raise StalePlan("the package changed after you read it; read it again before deciding")
    rec = dict(decision=decision, name=name, reason=reason, plan_hash=plan_hash, at=time.strftime("%Y-%m-%dT%H:%M:%S"),
               note="Secant applies nothing. An approved plan is carried out by the engineer outside the agent.")
    out = Path(package_file).with_suffix(".decision.json")
    out.write_text(json.dumps(rec, indent=1))
    return rec
