"""Read an incident from disk: a full-evidence folder of exports, one JSON file, or anything else, which ingest.anything translates first.

A full-evidence folder holds what the platform already records: alert.json, jobs.json, runs.json, changes.json,
metrics.json, sql.json, ledger.json, logs.jsonl and a read-only copy of the tables in snapshot.duckdb. With it the Court
can undo a change and replay the result, which is what lets it prove a cause. used_by.json may add which jobs use a part of
the platform that is on no map, such as {"dns-provider": ["load_orders"], "grafana": []}. Every file except alert.json is
optional: a missing one becomes missing evidence, never a guess.
"""
from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from guardrails.injection_guard import scan_for_injection
from schemas.incident_bundle import IncidentBundle
from schemas.problems import in_one_line
from secant_court.files import read_json, read_json_lines
from secant_court.status import normalise

ALERT_FILE = "alert.json"
_NODE_STATUS = {"FAILED": "FAILED", "PARTIAL": "DEGRADED", "SUCCESS": "HEALTHY"}


def _read(folder: Path, name: str, default: Any) -> Any:
    return read_json(folder / name, default)[0]


def _records(folder: Path, name: str) -> list[dict]:
    return [r for r in _read(folder, name, []) if isinstance(r, dict)]


class UnreadableBundle(ValueError):
    """The incident cannot be loaded at all, with the reason in plain words."""


def _fingerprint(day: dict | None) -> str | None:
    return ",".join(map(str, day["columns"])) if isinstance(day, dict) and day.get("columns") else None


def from_folder(folder: str | Path) -> IncidentBundle:
    folder = Path(folder)
    alert = _read(folder, ALERT_FILE, {})
    jobs, metrics, ledger = _read(folder, "jobs.json", {}), _read(folder, "metrics.json", {}), _read(folder, "ledger.json", {})
    if missing := [f for f in ("day", "node", "fired_at") if not alert.get(f)]:
        raise UnreadableBundle(f"{ALERT_FILE} is missing or incomplete: {', '.join(missing)}")
    jobs, metrics = ({str(k): v for k, v in group.items() if isinstance(v, dict)} for group in (jobs, metrics))
    day, node = str(alert["day"]), str(alert["node"])
    runs = [r for r in _records(folder, "runs.json") if str(r.get("day")) == day]
    changes = _records(folder, "changes.json")
    logs, _ = read_json_lines(folder / "logs.jsonl")

    status = {str(r["job"]): _NODE_STATUS.get(normalise(r.get("status")), "UNKNOWN") for r in runs if r.get("job")}
    nodes = [dict(node_id=j, node_type="job", status=status.get(j, "UNKNOWN")) for j in jobs]
    edges = []
    for job, spec in jobs.items():
        edges += [dict(upstream_id=t, downstream_id=job) for t in spec.get("inputs") or [] if t != job]
        edges += [dict(upstream_id=job, downstream_id=t, relation="writes") for t in spec.get("outputs") or [] if t != job]
    same_name = {n["node_id"]: n for n in nodes}  # a job is often named after the table it writes; the two are then one node
    for table in dict.fromkeys(t for spec in jobs.values() for t in [*(spec.get("inputs") or []), *(spec.get("outputs") or [])]):
        days = metrics.get(table) or {}
        before = max((d for d in days if d < day), default=None)
        shape = dict(schema_fingerprint=_fingerprint(days.get(day)), prior_healthy_fingerprint=_fingerprint(days.get(before)))
        if table in same_name:
            same_name[table].update(shape)
        else:
            nodes.append(dict(node_id=table, node_type="table", **shape))

    entries = [dict(ts=r.get("start"), component=r.get("job"), level="ERROR", msg=str(r["error"])) for r in runs if r.get("error")]
    entries += [dict(ts=e.get("ts"), component=e.get("node"), level=e.get("level", "INFO"), msg=str(e.get("msg", ""))) for e in logs]
    failures = [f"{r['job']}: {r['error']}" for r in runs if r.get("error") and not scan_for_injection(str(r["error"]))[0]]
    kind, metric = str(alert.get("kind", "alert")).replace("_", " "), alert.get("metric", node)
    expected = alert.get("expected", ledger.get(day))
    observed = alert.get("observed")
    return IncidentBundle(
        bundle_id=folder.name,
        signal=dict(
            signal_id=str(alert.get("id") or folder.name), timestamp=alert["fired_at"], component=node,
            source_system=str(alert.get("source") or "monitoring export"), severity=alert.get("severity") or "HIGH",
            title=str(alert.get("summary") or f"{kind} on {metric}"),
            description=str(alert.get("description") or "; ".join([f"{kind} on {metric} for {day}: observed {observed}, expected {expected}", *failures])),
            metrics={"observed": observed} if isinstance(observed, (int, float)) else {},
            related_alerts=[str(a["id"]) for a in _records(folder, "alerts.json") if a.get("id") and a.get("id") != alert.get("id")],
        ),
        lineage_nodes=nodes, lineage_edges=edges,
        fixtures=dict(
            logs=entries, metrics=metrics, config=_read(folder, "config.json", {}), past_incidents=_records(folder, "past_incidents.json"),
            git_diffs=[dict(commit=c.get("commit") or c.get("id"), component=c.get("target"), msg=c.get("summary", ""),
                            files=[c["file"]] if c.get("file") else [], timestamp=c.get("at")) for c in changes],
        ),
        reference=dict(expected=expected, source=alert.get("expected_from") or "ledger") if expected is not None else None,
        court_folder=str(folder.resolve()),
    )


def load_bundle(path: str | Path) -> IncidentBundle:
    """Any incident: this project's own two formats as they are, everything else translated into them first."""
    path = Path(path)
    if not path.exists():
        raise UnreadableBundle(f"{path.name} does not exist")
    if path.is_dir():
        alert = _read(path, ALERT_FILE, {})
        return from_folder(path) if all(alert.get(f) for f in ("day", "node", "fired_at")) else _translated(path)
    data, problem = read_json(path, {}) if path.suffix.lower() == ".json" else ({}, None)
    if "bundle_id" in data and "signal" in data:
        return _from_json(path, data)
    try:
        return _translated(path)
    except UnreadableBundle as exc:
        raise UnreadableBundle(f"{path.name} is not valid JSON ({problem})" if problem else str(exc)) from exc


def _translated(path: Path) -> IncidentBundle:
    """The evidence folder made from it is temporary, because it may hold what the export held, and goes away with the bundle."""
    from ingest.anything import NotAnIncident, read_any  # here, because it needs the database engine and the two formats above do not
    home = tempfile.TemporaryDirectory(prefix="secant_read_", ignore_cleanup_errors=True)
    try:
        bundle = from_folder(read_any(path, home.name))
    except NotAnIncident as exc:
        raise UnreadableBundle(str(exc)) from exc
    bundle.bundle_id, bundle._home = path.stem, home
    return bundle


def _from_json(path: Path, data: dict) -> IncidentBundle:
    """The file may name a `court_folder`, but only one inside its own directory: it is untrusted, so it cannot point the agent anywhere else on the machine."""
    named = data.pop("court_folder", None)
    if named:
        home = path.parent.resolve()
        target = (home / str(named)).resolve()
        if target.is_relative_to(home) and (target / ALERT_FILE).exists():
            data["court_folder"] = str(target)
        else:
            data["court_folder_refused"] = "outside the bundle directory, or not an evidence folder"
    try:
        return IncidentBundle.model_validate(data)
    except ValidationError as exc:
        raise UnreadableBundle(f"{path.name} is not an incident: {in_one_line(exc)}") from exc
