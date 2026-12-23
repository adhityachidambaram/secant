"""Adapter: the team's IncidentBundle (one JSON file) -> the Court's bundle folder, and back for the summary.
Read-only: it only writes a new folder in a temporary place. Every field it has to assume is listed in assumptions.json."""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

from schemas.incident_bundle import IncidentBundle


def _ts(v) -> str:
    if isinstance(v, datetime):
        return v.replace(tzinfo=None).isoformat(timespec="seconds")
    return str(v).replace("Z", "")[:19]


def to_court_folder(bundle: IncidentBundle, out: str | Path) -> Path:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    sig = bundle.signal
    fired = _ts(sig.timestamp)
    day = fired[:10]
    prev = (datetime.fromisoformat(day) - timedelta(days=1)).date().isoformat()
    assumptions: list[str] = []

    job_of = {n.node_id: f"build_{n.node_id}" for n in bundle.lineage_nodes}
    if sig.component not in job_of:
        job_of[sig.component] = f"build_{sig.component}"
    ups: dict[str, list[str]] = {}
    for e in bundle.lineage_edges:
        ups.setdefault(e.downstream_id, []).append(e.upstream_id)
    jobs = {job_of[t]: dict(inputs=ups.get(t, []), outputs=[t], region=None, account=None, api=None) for t in job_of}

    status = {n.node_id: n.status for n in bundle.lineage_nodes}
    runs = []
    for t, j in job_of.items():
        st = status.get(t, "HEALTHY")
        failed = st in ("FAILED", "DEGRADED")
        err = sig.description if t == sig.component else (f"{t} is {st.lower()}" if failed else "")
        runs.append(dict(job=j, day=day, start=fired, status="FAILED" if failed else "SUCCESS", error=err))
    if any(r["status"] == "FAILED" for r in runs):
        assumptions.append("run start times are the alert time: the bundle has no run history")

    changes = []
    for i, d in enumerate(bundle.fixtures.get("git_diffs", []) or []):
        text = str(d.get("msg", ""))
        target = next((job_of[t] for t in job_of if t.lower() in text.lower()), job_of[sig.component])
        at = _ts(d["timestamp"]) if d.get("timestamp") else f"{day}T00:00:00"
        if not d.get("timestamp"):
            assumptions.append(f"change {d.get('commit', i)} has no time; placed at the start of {day}")
        changes.append(dict(id=str(d.get("commit") or f"c{i}"), at=at, kind="code", target=target, summary=text,
                            file=(d.get("files") or [None])[0], commit=d.get("commit")))

    logs = []
    for e in bundle.fixtures.get("logs", []) or []:
        if isinstance(e, dict):
            logs.append(dict(ts=_ts(e.get("ts") or e.get("timestamp") or fired), node=e.get("component") or sig.component,
                             level=e.get("level", "INFO"), msg=str(e.get("msg", ""))))

    metrics: dict = {}
    for n in bundle.lineage_nodes:
        if n.schema_fingerprint and n.prior_healthy_fingerprint:
            metrics[n.node_id] = {prev: dict(columns=[n.prior_healthy_fingerprint]), day: dict(columns=[n.schema_fingerprint])}
        elif n.metrics:
            metrics[n.node_id] = {day: {k: v for k, v in n.metrics.items() if isinstance(v, (int, float))}}

    ref = bundle.reference if hasattr(bundle, "reference") else None
    alert = dict(id=sig.signal_id, day=day, node=job_of[sig.component], fired_at=fired,
                 kind="value_mismatch" if ref else "failure", observed=sig.metrics.get("observed"),
                 expected=(ref or {}).get("expected"), summary=sig.title, description=sig.description)
    ledger = {day: ref["expected"]} if ref and ref.get("expected") is not None else {}
    if not ledger:
        assumptions.append("no independent reference (ledger) in the bundle")

    for name, obj in (("alert.json", alert), ("jobs.json", jobs), ("runs.json", runs), ("changes.json", changes),
                      ("metrics.json", metrics), ("ledger.json", ledger), ("assumptions.json", assumptions)):
        (out / name).write_text(json.dumps(obj, indent=1, default=str))
    (out / "logs.jsonl").write_text("\n".join(json.dumps(x) for x in logs))
    return out
