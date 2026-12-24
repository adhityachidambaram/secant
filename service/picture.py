"""What the screens draw, taken from the evidence folder once and stored with the package: the pipeline, its numbers by day, its runs and edits."""
from __future__ import annotations

import difflib
from pathlib import Path

from guardrails.injection_guard import shown
from schemas.approval_package import ApprovalPackage
from secant_court.bundle import Bundle
from secant_court.files import read_json
from secant_court.health import abnormal

DAYS, DIFF_LINES = 30, 80


def signal(folder: Path) -> dict:
    """The one abnormal number and the days before it, so a page can show it while the investigation is still running."""
    with Bundle(folder) as b:
        day, node = b.alert["day"], b.alert["node"]
        return dict(day=day, report=node, alert={k: b.alert.get(k) for k in ("fired_at", "kind", "metric", "observed", "expected")}, totals=_totals(b, node, day))


def draw(folder: Path, package: ApprovalPackage) -> dict:
    court = package.court or {}
    with Bundle(folder) as b:
        day, node = b.alert["day"], b.alert["node"]
        path = b.ancestors(node) | {node}
        return dict(day=day, report=node, alert={k: b.alert.get(k) for k in ("fired_at", "kind", "metric", "observed", "expected")}, **_graph(b, court, path),
                    totals=_totals(b, node, day), tables={t: _by_day(b.metrics[t]) for j in sorted(path) for t in b.jobs[j]["outputs"] if t in b.metrics},
                    runs=[{k: r.get(k) for k in ("job", "status", "start", "end")} | dict(error=shown(r["error"])) for r in b.runs if r["day"] == day],
                    changes=[_edit(c, court) for c in b.changes], findings=read_json(folder / "findings.json", [])[0], source=read_json(folder / "source.json", {})[0])


def _graph(b: Bundle, court: dict, path: set[str]) -> dict:
    """Jobs and tables with their state on the day. A job named after the table it writes is one box."""
    day, failed = b.alert["day"], {r["job"]: r["status"] for r in b.runs if r["day"] == b.alert["day"]}
    causes = set(court.get("causes") or [])
    changed = {c["target"] for c in b.changes if f"change:{c['id']}" in causes} | {c.split(":", 1)[-1] for c in causes}
    nodes, edges = {}, set()
    for job, meta in b.jobs.items():
        nodes[job] = dict(id=job, kind="report" if job == b.alert["node"] else "job", state={"FAILED": "failed", "PARTIAL": "failed", "SKIPPED": "skipped"}.get(failed.get(job, ""), "ok"), why=None)
    for job, meta in b.jobs.items():
        for t in (*meta["inputs"], *meta["outputs"]):
            box = nodes.setdefault(t, dict(id=t, kind="table", state="unknown", why=None))
            why = abnormal(b, t, day)
            if why and box["state"] != "failed":
                box.update(state="abnormal", why=str(why))
            elif why is False and box["state"] == "unknown":
                box["state"] = "ok"
        edges |= {(t, job) for t in meta["inputs"] if t != job} | {(job, t) for t in meta["outputs"] if t != job}
    for job, r in ((r["job"], r) for r in b.runs if r["day"] == day and r["status"] in ("FAILED", "PARTIAL")):
        nodes[job]["why"] = shown(r["error"])
    if court.get("verdict") != "FALSE_ALARM" and nodes[b.alert["node"]]["state"] == "ok":
        nodes[b.alert["node"]].update(_the_report(b.alert))
    layers, hit = _layers(set(nodes), edges), _built_from(changed & set(nodes), edges)
    on_path = path | {t for j in path for t in (*b.jobs[j]["inputs"], *b.jobs[j]["outputs"])}
    for name, box in nodes.items():
        box.update(layer=layers[name], on_path=name in on_path, root=name in changed, hit=name in hit)
    return dict(nodes=sorted(nodes.values(), key=lambda n: (n["layer"], n["id"])), edges=sorted(edges))


def _the_report(alert: dict) -> dict:
    seen, expected = alert.get("observed"), alert.get("expected")
    if seen is None:
        return dict(state="failed", why="no number for the day")
    return dict(state="abnormal", why=f"{seen:,.2f} instead of {expected:,.2f}") if expected not in (None, seen) else {}


def _built_from(start: set[str], edges: set[tuple[str, str]]) -> set[str]:
    """Everything downstream of these boxes, without the boxes themselves."""
    reached, new = set(start), set(start)
    while new:
        new = {b for a, b in edges if a in new} - reached
        reached |= new
    return reached - start


def _layers(names: set[str], edges: set[tuple[str, str]]) -> dict[str, int]:
    """How many steps from the sources, the longest way. A loop in the map is cut after as many rounds as there are boxes."""
    layer = dict.fromkeys(names, 0)
    for _ in names:
        moved = {b: layer[a] + 1 for a, b in edges if layer[a] + 1 > layer[b]}
        if not moved or max(moved.values()) > len(names):
            break
        for name, at in moved.items():
            layer[name] = max(layer[name], at)
    return layer


def _totals(b: Bundle, node: str, day: str) -> list[dict]:
    table = next(iter(b.jobs[node]["inputs"]), "")
    days = sorted(d for d in {*b.ledger, *(b.metrics.get(table) or {})} if d <= day)[-DAYS:]
    return [dict(day=d, report=b.day_total(table, d), ledger=b.ledger.get(d)) for d in days]


def _by_day(measured: dict[str, dict]) -> list[dict]:
    return [dict(day=d, **{k: measured[d].get(k) for k in ("rows", "mean", "dup_share")}) for d in sorted(measured)[-DAYS:]]


def _edit(c: dict, court: dict) -> dict:
    lines = [(str(c.get(side) or "")).splitlines() for side in ("before", "after")]
    diff = [line for line in difflib.unified_diff(*lines, lineterm="", n=2) if not line.startswith(("---", "+++"))]
    return dict(id=f"change:{c['id']}", at=c["at"], kind=c["kind"], target=c["target"], summary=shown(c["summary"]), file=c.get("file"), commit=c.get("commit"),
                verdict=((court.get("suspects") or {}).get(f"change:{c['id']}") or {}).get("verdict"), diff=[shown(line) for line in diff[:DIFF_LINES]], cut=len(diff) > DIFF_LINES)
