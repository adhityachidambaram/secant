"""Level 2: a minimal remedy for the convicted cause, labelled PROPOSED_NOT_APPLIED, validated only on a read-only copy.

Nothing here writes to the platform. A proposed SQL patch is replayed on the read-only snapshot; a config, permission or
data remedy is described with its inverse and the check that proves it, taken from the playbook of the cause's domain.
"""
from __future__ import annotations

import difflib
import hashlib
import json
from pathlib import Path

from . import court


def _diff(before: str, after: str, path: str) -> str:
    return "".join(difflib.unified_diff((before or "").splitlines(True), (after or "").splitlines(True),
                                        fromfile=f"a/{path}", tofile=f"b/{path} (PROPOSED, NOT APPLIED)"))


def _playbook(domain: str) -> dict:
    return next((pb for pb in court.PLAYBOOKS if pb["domain"] == domain), {"fixes": ["escalate"], "validate": "a person checks"})


def recommend(bundle_path: Path, pkg: dict) -> dict:
    b = court.Bundle(bundle_path)
    root = pkg.get("root")
    pb = _playbook(pkg.get("domain", ""))
    rec = dict(status="PROPOSED_NOT_APPLIED", cause=root, domain=pkg.get("domain"), fix_types_allowed=pb.get("fixes"),
               impacted=pkg.get("blast_radius", []), risks=[], validation=None, rollback=None, patch=None, file=None,
               alternatives=[])
    if pkg.get("verdict") in ("FALSE_ALARM",):
        rec.update(fix_type="none", summary="No change: the alert recovered and matches the ledger.", validation="ledger check already passed")
        return _seal(rec)
    if not root or pkg.get("band") == "LOW":
        rec.update(fix_type="escalate", summary="Evidence does not settle the cause; send back for more investigation or escalate.",
                   validation="re-run the Court once the missing evidence is added: " + ", ".join(pkg.get("missing_evidence") or ["more logs or a snapshot"]))
        rec["alternatives"] = [{"fix_type": "wait", "why": "if a provider degradation is recovering"}]
        return _seal(rec)
    kind, _, rid = root.partition(":")
    ch = next((c for c in b.changes if c["id"] == rid), None)
    day, ledger = pkg.get("alert_day"), None
    if ch and ch["kind"] == "sql" and ch.get("before"):
        rec.update(fix_type="code", file=ch.get("file"), commit=ch.get("commit"), patch=_diff(ch["after"], ch["before"], ch.get("file", "model.sql")),
                   summary=f"Revert the SQL change {ch['id']} ({ch['summary']}).")
        a = b.alert
        ledger = b.ledger.get(a["day"], a.get("expected"))
        val, err = court._run(b, ch["before"], a["day"])
        if err is None and val is not None:
            closed = None if a.get("observed") is None else round(100 * (val - a["observed"]) / max(abs(ledger - a["observed"]), 1e-9))
            rec["validation"] = dict(method="patched SQL replayed on the read-only snapshot", result=val, ledger=ledger,
                                     gap_closed_pct=closed, passes=abs(val - ledger) / ledger < 0.005 or (closed is not None and closed >= 15))
        rec["rollback"] = "Re-apply the current SQL (the reverse of this diff); backfill the affected day after either change."
    elif ch and ch["kind"] in ("config",) and ch.get("before") is not None:
        rec.update(fix_type="config", file=ch.get("file"), commit=ch.get("commit"),
                   patch=_diff(f"{ch['target']}: {ch['after']}\n", f"{ch['target']}: {ch['before']}\n", ch.get("file", "config.yaml")),
                   summary=f"Restore the earlier value ({ch['after']} back to {ch['before']}).",
                   validation=f"dry run on the next window: row counts back inside the healthy range; then: {pb.get('validate')}",
                   rollback=f"Set it back to {ch['after']}.")
    elif ch and ch["kind"] == "permission":
        rec.update(fix_type="permission", file=ch.get("file"), summary=f"Restore the read role removed by {ch['id']}, scoped to the one object.",
                   validation="a read-only probe with the job's identity can read the object; the failing jobs pass on rerun",
                   rollback="Remove the role again.")
        rec["risks"].append("Wider access than before if the role is restored at a broader scope; owner of the access review must approve.")
    elif ch and ch["kind"] == "data_source":
        rec.update(fix_type="data correction", summary=f"Quarantine the new-looking rows from {ch['target']} for the bad day and ask the producer to resend; keep a restore point.",
                   validation=pkg["suspects"][root]["tests"].get("T5", ("", "re-run the data replay"))[1],
                   rollback="Restore the quarantined rows from the restore point.")
        rec["alternatives"] = [{"fix_type": "escalate", "why": "the producer owns the feed"}]
    elif ch and ch["kind"] in ("deploy", "script", "schema"):
        rec.update(fix_type="code" if ch["kind"] != "script" else "infra", file=ch.get("file"), commit=ch.get("commit"),
                   summary=f"Roll back {ch['id']} ({ch['summary']}) to the last release that ran healthy days.",
                   validation=f"replay the bad day on a copy with the earlier release; {pb.get('validate')}",
                   rollback="Roll forward again once a fix is reviewed.")
    elif kind in ("service", "api"):
        rec.update(fix_type="wait", summary=f"Wait for {rid} to recover, then rerun and backfill the affected jobs.",
                   validation="sibling jobs on the same dependency succeed again",
                   rollback="Nothing to roll back.")
        rec["alternatives"] = [{"fix_type": "escalate", "why": "if the provider's status shows no recovery"}]
    elif kind == "job":
        rec.update(fix_type="config", summary=f"Rerun {rid} after fixing its resource limit or input, as the error says.",
                   validation="the rerun succeeds and its output rows are inside the healthy range", rollback="Nothing to roll back.")
    else:
        rec.update(fix_type="escalate", summary="Escalate to the owning team with this package.", validation="their confirmation")
    rec["risks"] += [f"Downstream outputs that rebuild after the fix: {', '.join(rec['impacted']) or 'none listed'}",
                     "A backfill reruns jobs; schedule it outside the report window."]
    return _seal(rec)


def _seal(rec: dict) -> dict:
    rec["plan_hash"] = hashlib.sha256(json.dumps({k: v for k, v in rec.items() if k != "plan_hash"}, sort_keys=True, default=str).encode()).hexdigest()[:16]
    return rec
