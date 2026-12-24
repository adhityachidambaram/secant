"""The same incidents in formats this project did not design, to see whether the answer survives the translation.

python -m bench.foreign write   --incidents runs/fresh --out runs/foreign [--shapes ticket services]
python -m bench.foreign compare --incidents runs/fresh --foreign runs/foreign --out runs/foreign.json
python -m bench.foreign google  --seed 7 --n 3 --out runs/google.json    (incidents in Google Cloud's own export formats)

A format changes names, nesting, units of time and file types. It adds no hint and leaves nothing out, so any difference comes from the reading."""
from __future__ import annotations

import argparse
import csv
import difflib
import hashlib
import json
import random
import shutil
import sys
import tempfile
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bench.scenarios import cloud
from bench.stats import wilson
from bench.suite import WORKERS, judge
from agent.court import stay_a_lead_when_unread
from ingest.anything import read_any
from secant_court import court

NAMES = ("alert", "alerts", "jobs", "runs", "changes", "metrics", "ledger", "past_incidents", "sql", "contract")


def _load(folder: Path) -> dict[str, Any]:
    d = {n: json.loads((folder / f"{n}.json").read_text(encoding="utf-8")) if (folder / f"{n}.json").exists() else {} for n in NAMES}
    logs = folder / "logs.jsonl"
    d["logs"] = [json.loads(x) for x in logs.read_text(encoding="utf-8").splitlines() if x.strip()] if logs.exists() else []
    d["changes"] = [{**c, "summary": c.get("summary") or ""} for c in d["changes"] if c.get("at")]  # the damaged incidents hold changes without a time, which no other format could write
    return d


def _json(file: Path, value: Any) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(value, indent=1, default=str), encoding="utf-8", newline="\n")


def _csv(file: Path, rows: list[dict]) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with file.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, list(dict.fromkeys(k for r in rows for k in r)), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _text(file: Path, text: str) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8", newline="\n")


def _diff(c: dict, file: str) -> str:
    before, after = ((c.get(k) or "").splitlines() for k in ("before", "after"))
    return "\n".join([f"diff --git a/{file} b/{file}", *difflib.unified_diff(before, after, f"a/{file}", f"b/{file}", lineterm="")]) if before or after else ""


def _file(c: dict) -> str:
    folder, end = dict(sql=("models", "sql"), schema=("schemas", "json"), permission=("infra/iam", "tf"), config=("config", "yaml"), data_source=("sources", "yaml")).get(c["kind"], ("src", "py"))
    return f"{folder}/{c['target']}.{end}"


def _epoch(ts: str, unit: int = 1) -> int:
    return int(datetime.fromisoformat(ts).replace(tzinfo=UTC).timestamp() * unit)


def _with_rows(folder: Path, out: Path, d: dict, queries: str) -> None:
    if (folder / "snapshot.duckdb").exists():
        shutil.copy(folder / "snapshot.duckdb", out / "warehouse.duckdb")
    if (folder / "telemetry.csv").exists():
        shutil.copy(folder / "telemetry.csv", out / "node_metrics.csv")
    for job, query in d["sql"].items():
        _text(out / queries / f"{job}.sql", query)


def _said(alert: dict) -> str:
    kinds = dict(value_mismatch="Reconciliation break", unusual_level="Unusual value", freshness="Late data", failure="Job failure")
    text = f"{kinds.get(alert.get('kind', ''), 'Alert')} on {alert.get('metric') or alert['node']}: "
    if alert.get("observed") is not None and alert.get("expected") is not None:
        return f"{text}observed {alert['observed']}, expected {alert['expected']}"
    return text + str(alert.get("summary") or dict(freshness="data is late", failure="the job failed", value_mismatch="the value does not match").get(alert.get("kind", ""), "abnormal"))


def ticket(folder: Path, out: Path, d: dict) -> None:
    """One JSON file, as an incident tool exports it: other names, times with a zone, changes as commits with a diff."""
    a = d["alert"]
    _json(out / "incident.json", dict(
        incident_id=a["id"], title=_said(a), severity="P2", detected_at=f"{a['fired_at']}Z", affected_component=a["node"], business_date=a["day"], observed_value=a.get("observed"), expected_value=a.get("expected"),
        evidence=dict(
            logs=[dict(timestamp=f"{x['ts']}Z", severity=x["level"], service=x["node"], message=x["msg"]) for x in d["logs"]],
            recent_changes=[dict(commit=c["id"], author="dev", timestamp=f"{c['at']}Z", message=c["summary"], files_changed=[_file(c)], type=c["kind"], affects=c.get("reaches") or None, diff=_diff(c, _file(c))) for c in d["changes"]],
            run_history=[dict(job=r["job"], business_date=r["day"], state=r["status"].lower(), started_at=f"{r['start']}Z", error_message=r.get("error") or None) for r in d["runs"]],
            table_stats=[dict(table=t, date=day, row_count=m.get("rows"), avg_value=m.get("mean"), duplicate_ratio=m.get("dup_share"), columns=m.get("columns")) for t, days in d["metrics"].items() for day, m in days.items()],
            pipeline=[dict(job=j, reads=m["inputs"], writes=m["outputs"], region=m.get("region"), service_account=m.get("account"), external_api=m.get("api")) for j, m in d["jobs"].items()],
            related_alerts=[dict(alert_id=x["id"], component=x["node"], detected_at=f"{x['fired_at']}Z", title="alert") for x in d["alerts"] or []],
            past_incidents=[dict(id=p["id"], title=p["summary"], error_signature=p.get("signature")) for p in d["past_incidents"] or []],
            settlement_ledger=[dict(date=k, total=v) for k, v in d["ledger"].items()])))
    _with_rows(folder, out, d, "sql")


def services(folder: Path, out: Path, d: dict) -> None:
    """One YAML-like tree by service, times as seconds since 1970, dependencies between services instead of tables."""
    a, writer = d["alert"], {t: j for j, m in d["jobs"].items() for t in m["outputs"]}
    tree = {j: dict(depends_on=sorted({writer.get(t, t) for t in m["inputs"]}), produces=m["outputs"], region=m.get("region"), runs_as=m.get("account"), calls=m.get("api"),
                    executions=[dict(for_date=r["day"], outcome=r["status"], begin=_epoch(r["start"]), failure_reason=r.get("error") or "") for r in d["runs"] if r["job"] == j],
                    log=[dict(t=_epoch(x["ts"], 1000), lvl=x["level"], text=x["msg"]) for x in d["logs"] if x["node"] == j]) for j, m in d["jobs"].items()}
    _json(out / "export.json", dict(alarm=dict(key=a["id"], on=a["node"], raised=_epoch(a["fired_at"]), for_date=a["day"], message=_said(a), actual=a.get("observed"), target=a.get("expected")), services=tree,
                                    deployments=[dict(ref=c["id"], when=_epoch(c["at"]), component=c["target"], category=c["kind"], note=c["summary"], impacted=c.get("reaches") or None, old=c.get("before"), new=c.get("after")) for c in d["changes"]],
                                    daily={t: {day: dict(rowcount=m.get("rows"), average=m.get("mean"), dup_pct=m.get("dup_share"), fields=m.get("columns")) for day, m in days.items()} for t, days in d["metrics"].items()},
                                    ledger=d["ledger"], history=[dict(ref=p["id"], what_happened=p["summary"], fingerprint=p.get("signature")) for p in d["past_incidents"] or []]))
    _with_rows(folder, out, d, "queries")


def spreadsheets(folder: Path, out: Path, d: dict) -> None:
    """A folder of CSV files, and the alert as one row."""
    a = d["alert"]
    _csv(out / "alert.csv", [dict(alert_id=a["id"], alert_name=_said(a), triggered_at=a["fired_at"].replace("T", " "), component=a["node"], data_date=a["day"], observed=a.get("observed"), expected=a.get("expected"))])
    _csv(out / "job_runs.csv", [dict(job_name=r["job"], run_date=r["day"], status=r["status"], start_time=r["start"].replace("T", " "), error=r.get("error", "")) for r in d["runs"]])
    _csv(out / "dependencies.csv", [dict(parent=t, child=j) for j, m in d["jobs"].items() for t in m["inputs"]] + [dict(parent=j, child=t) for j, m in d["jobs"].items() for t in m["outputs"] if t != j])
    _csv(out / "job_settings.csv", [dict(job_name=j, region=m.get("region") or "", service_account=m.get("account") or "", api=m.get("api") or "") for j, m in d["jobs"].items()])
    _csv(out / "change_log.csv", [dict(change_id=c["id"], changed_at=c["at"].replace("T", " "), component=c["target"], change_type=c["kind"], description=c["summary"], affected_jobs="; ".join(c.get("reaches") or []), old_value=c.get("before") or "", new_value=c.get("after") or "") for c in d["changes"]])
    _csv(out / "table_stats.csv", [dict(table_name=t, stat_date=day, row_count=m.get("rows"), avg_value=m.get("mean"), duplicate_rate=m.get("dup_share"), column_list="|".join(m.get("columns") or [])) for t, days in d["metrics"].items() for day, m in days.items()])
    _csv(out / "settlement_totals.csv", [dict(date=k, amount=v) for k, v in d["ledger"].items()])
    _csv(out / "known_errors.csv", [dict(case_id=p["id"], what=p["summary"], error_pattern=p.get("signature", "")) for p in d["past_incidents"] or []])
    _csv(out / "logs.csv", [dict(timestamp=x["ts"].replace("T", " "), level=x["level"], job_name=x["node"], message=x["msg"]) for x in d["logs"]])
    _with_rows(folder, out, d, "sql")


def text(folder: Path, out: Path, d: dict) -> dict[str, str]:
    """What a person would paste: a note, the output of git log, log files, and dependencies drawn with arrows. Changes are known by their commit, so the ids are returned."""
    commit = {c["id"]: hashlib.sha1(c["id"].encode(), usedforsecurity=False).hexdigest() for c in d["changes"]}
    a = d["alert"]
    _text(out / "incident.md", f"# Incident {a['id']}\n\nReported at {a['fired_at'].replace('T', ' ')} UTC for {a['day']}.\n\n{a['node']}: {_said(a)}\n")
    _text(out / "lineage.txt", "\n".join([f"{t} -> {j}" for j, m in d["jobs"].items() for t in m["inputs"]] + [f"{j} -> {t}" for j, m in d["jobs"].items() for t in m["outputs"] if t != j]) + "\n")
    commits = []
    for c in sorted(d["changes"], key=lambda c: c["at"], reverse=True):
        when = datetime.fromisoformat(c["at"]).strftime("%a %b %d %H:%M:%S %Y +0000")
        affects = f"\n    Affects: {', '.join(c['reaches'])}\n" if c.get("reaches") else ""
        commits.append(f"commit {commit[c['id']]}\nAuthor: Dev <dev@example.com>\nDate:   {when}\n\n    {c['summary']}\n{affects}\n{_diff(c, _file(c)) or _file(c)}\n")
    _text(out / "git_log.txt", "\n".join(commits))
    for j in {x["node"] for x in d["logs"]}:
        _text(out / "logs" / f"{j}.log", "".join(f"{x['ts'].replace('T', ' ')},000 {x['level']:5} [{j}] {x['msg']}\n" for x in d["logs"] if x["node"] == j))
    _csv(out / "row_counts.csv", [dict(table=t, date=day, rows=m.get("rows"), mean=m.get("mean"), dup_share=m.get("dup_share")) for t, days in d["metrics"].items() for day, m in days.items()])
    _csv(out / "ledger.csv", [dict(day=k, total=v) for k, v in d["ledger"].items()])
    rows = "".join(f"| {j} | {m.get('region') or ''} | {m.get('account') or ''} | {m.get('api') or ''} |\n" for j, m in d["jobs"].items())
    _text(out / "runbook.md", f"# Runbook\n\n## Jobs\n\n| Job | Region | Service account | External API |\n|---|---|---|---|\n{rows}")
    for p in d["past_incidents"] or []:
        _text(out / "postmortems" / f"{p['id']}.md", f"# {p['id']}\n\n{p['summary']}\n\nError: {p.get('signature') or ''}\n")
    _with_rows(folder, out, d, "queries")
    return {c[:10]: i for i, c in commit.items()}


def events(folder: Path, out: Path, d: dict) -> None:
    """One stream of events in the CloudEvents envelope, as a message bus keeps it."""
    a, stream = d["alert"], []

    def event(kind: str, at: str, subject: str, **data: Any) -> None:
        stream.append(dict(specversion="1.0", id=f"ev-{len(stream) + 1:06d}", source="/platform/data", type=f"com.example.{kind}", time=f"{at}Z", subject=subject, datacontenttype="application/json", data={k: v for k, v in data.items() if v is not None}))
    first = min((r["start"] for r in d["runs"]), default=a["fired_at"])
    for j, m in d["jobs"].items():
        event("job.registered", first, j, jobName=j, reads=m["inputs"], writes=m["outputs"], region=m.get("region"), serviceAccount=m.get("account"), externalApi=m.get("api"))
    for r in d["runs"]:
        event("job.run.finished", r.get("end") or r["start"], r["job"], jobName=r["job"], runDate=r["day"], startedAt=f"{r['start']}Z", state=r["status"].lower(), errorMessage=r.get("error") or None)
    for c in d["changes"]:
        event("change.merged", c["at"], c["target"], changeId=c["id"], title=c["summary"], category=c["kind"], component=c["target"], before=c.get("before"), after=c.get("after"), impactedJobs=c.get("reaches") or None)
    for x in d["logs"]:
        event("log.written", x["ts"], x["node"], severity=x["level"], message=x["msg"])
    for t, days in d["metrics"].items():
        for day, m in days.items():
            event("table.profiled", f"{day}T23:59:00", t, tableName=t, date=day, rowCount=m.get("rows"), meanValue=m.get("mean"), duplicateShare=m.get("dup_share"), columns=m.get("columns"))
    for day, value in d["ledger"].items():
        event("ledger.posted", f"{day}T23:59:00", "ledger", ledgerDate=day, total=value)
    for p in d["past_incidents"] or []:
        event("incident.closed", first, p["id"], incidentId=p["id"], title=p["summary"], signature=p.get("signature"))
    event("alert.fired", a["fired_at"], a["node"], alertId=a["id"], title=_said(a), component=a["node"], businessDate=a["day"], observedValue=a.get("observed"), expectedValue=a.get("expected"))
    _text(out / "events.jsonl", "".join(json.dumps(e, default=str) + "\n" for e in sorted(stream, key=lambda e: e["time"])))
    _with_rows(folder, out, d, "sql")


def artifacts(folder: Path, out: Path, d: dict) -> dict[str, str]:
    """What four tools leave behind: dbt's manifest and run results, GitHub's list of commits, a PagerDuty webhook, and logs as Elastic stores them.
    Written when the reader was thought to be finished. That reader got 5 of 148 such bundles right; what it failed on was then corrected."""
    a, writer = d["alert"], {t: j for j, m in d["jobs"].items() for t in m["outputs"]}
    node = {j: f"model.shop.{j}" for j in d["jobs"]}
    sources = sorted({t for m in d["jobs"].values() for t in m["inputs"]} - set(writer))
    _json(out / "webhook.json", dict(event=dict(id="01DEV", event_type="incident.triggered", resource_type="incident", occurred_at=f"{a['fired_at']}Z", data=dict(
        id=a["id"], type="incident", title=_said(a), status="triggered", urgency="high", created_at=f"{a['fired_at']}Z", service=dict(id="PSVC1", summary=a["node"], type="service_reference")))))
    _json(out / "target" / "manifest.json", dict(metadata=dict(dbt_version="1.8.3", project_name="shop"),
        nodes={node[j]: dict(unique_id=node[j], name=j, resource_type="model", alias=(m["outputs"] or [j])[0], relation_name=f'"shop"."main"."{(m["outputs"] or [j])[0]}"', raw_code=d["sql"].get(j, ""),
                             config=dict(materialized="table", region=m.get("region"), service_account=m.get("account")), depends_on=dict(macros=[], nodes=[node[writer[t]] if t in writer else f"source.shop.raw.{t}" for t in m["inputs"]])) for j, m in d["jobs"].items()},
        sources={f"source.shop.raw.{t}": dict(unique_id=f"source.shop.raw.{t}", name=t, source_name="raw", resource_type="source") for t in sources}))
    for day in sorted({r["day"] for r in d["runs"]}):
        _json(out / "target" / f"run_results_{day}.json", dict(metadata=dict(generated_at=f"{day}T23:00:00Z", invocation_id=f"run-{day}"), results=[
            dict(unique_id=node[r["job"]], status=dict(SUCCESS="success", FAILED="error", SKIPPED="skipped").get(r["status"], r["status"].lower()), timing=[dict(name="execute", started_at=f"{r['start']}Z", completed_at=f"{r.get('end') or r['start']}Z")],
                 message=r.get("error") or "OK", adapter_response=dict(rows_affected=(d["metrics"].get((d["jobs"].get(r["job"], {}).get("outputs") or [""])[0], {}).get(day) or {}).get("rows"))) for r in d["runs"] if r["day"] == day]))
    sha = {c["id"]: hashlib.sha1(c["id"].encode(), usedforsecurity=False).hexdigest() for c in d["changes"]}
    _json(out / "commits.json", [dict(sha=sha[c["id"]], commit=dict(author=dict(name="Dev", email="dev@example.com", date=f"{c['at']}Z"), message=c["summary"] + (f"\n\nAffects: {', '.join(c['reaches'])}" if c.get("reaches") else "")),
                                      files=[dict(filename=_file(c), status="modified", patch=_diff(c, _file(c)).partition("\n")[2])]) for c in d["changes"]])
    _text(out / "logs.ndjson", "".join(json.dumps({"@timestamp": f"{x['ts']}Z", "log": dict(level=x["level"].lower()), "service": dict(name=x["node"]), "message": x["msg"]}) + "\n" for x in d["logs"]))
    _csv(out / "finance_totals.csv", [dict(date=k, settled_amount=v) for k, v in d["ledger"].items()])
    if (folder / "snapshot.duckdb").exists():
        shutil.copy(folder / "snapshot.duckdb", out / "shop.duckdb")
    return {s: i for i, s in sha.items()} | {s[:10]: i for i, s in sha.items()} | {node[j]: j for j in node}


SHAPES: dict[str, Callable[[Path, Path, dict], dict[str, str] | None]] = dict(ticket=ticket, services=services, spreadsheets=spreadsheets, text=text, events=events, artifacts=artifacts)


def _write(job: tuple[Path, Path, str]) -> dict[str, str]:
    folder, out, shape = job
    target = out / shape / folder.name
    target.mkdir(parents=True, exist_ok=True)
    return SHAPES[shape](folder, target, _load(folder)) or {}


def write(incidents: Path, out: Path, shapes: list[str], every: int = 1) -> int:
    if out.exists() and any(out.iterdir()) and not (out / "shapes.json").exists():
        raise SystemExit(f"{out} holds other files; choose a new folder")
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    ids = [r["id"] for r in json.loads((incidents / "index.json").read_text(encoding="utf-8"))["incidents"]][::every]
    jobs = [(incidents / i, out, s) for s in shapes for i in ids]
    with ProcessPoolExecutor(WORKERS) as pool:
        renamed = list(pool.map(_write, jobs, chunksize=8))
    _json(out / "shapes.json", dict(shapes=shapes, incidents=ids, renamed={f"{s}/{folder.name}": names for (folder, _, s), names in zip(jobs, renamed) if names}))
    return len(jobs)


def _answer(folder: Path) -> dict:
    """What the agent would answer: the Court's verdict, with the agent's limit for bundles that could only partly be read."""
    import tempfile

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        try:
            source = folder if (folder / "runs.json").exists() and (folder / "jobs.json").exists() else read_any(folder, tmp)
            k = court.investigate(source)
            if source != folder:
                stay_a_lead_when_unread(k, json.loads((source / "source.json").read_text(encoding="utf-8")))
        except Exception as exc:
            return dict(error=f"{type(exc).__name__}: {str(exc)[:200]}")
    return {f: k.get(f) for f in ("verdict", "root", "band", "suspects", "others_confirmed", "others_plausible") if f in k}


def compare(incidents: Path, foreign: Path) -> dict:
    kept = json.loads((foreign / "shapes.json").read_text(encoding="utf-8"))
    keys = {r["id"]: r for r in json.loads((incidents / "index.json").read_text(encoding="utf-8"))["incidents"]}
    ids, shapes = kept["incidents"], ["native", *kept["shapes"]]
    folders = [incidents / i if s == "native" else foreign / s / i for s in shapes for i in ids]
    with ProcessPoolExecutor(WORKERS) as pool:
        answers = list(pool.map(_answer, folders, chunksize=4))
    out: dict[str, Any] = {}
    for n, s in enumerate(shapes):
        mine, native = [_called(k, kept["renamed"].get(f"{s}/{i}", {})) for i, k in zip(ids, answers[n * len(ids):(n + 1) * len(ids)])], answers[:len(ids)]
        marks = [judge(keys[i]["key"], k) for i, k in zip(ids, mine)]
        out[s] = dict(incidents=len(ids), not_read=sum("error" in k for k in mine), right=sum(m["right"] for m in marks), settled_right=sum(m["right"] and m["settled"] for m in marks),
                      settled_wrong=sum(m["settled"] and not m["right"] for m in marks), right_95=wilson(sum(m["right"] for m in marks), len(ids)),
                      different=[dict(id=i, group=keys[i]["group"], case=keys[i]["case"], native=_short(a), foreign=_short(b)) for i, a, b, m, w in zip(ids, native, mine, marks, [judge(keys[i]["key"], k) for i, k in zip(ids, native)]) if (m["right"], m["settled"]) != (w["right"], w["settled"])])
    return out


def _cloud(job: tuple[str, int]) -> dict:
    """One Google Cloud incident: built, read and investigated in folders of its own."""
    case, seed = job
    with tempfile.TemporaryDirectory() as given, tempfile.TemporaryDirectory() as read:
        key = cloud.build(Path(given) / "bundle", seed, case)
        k = court.investigate(read_any(Path(given) / "bundle", Path(read)))
    return dict(case=case, seed=seed, want=key["cause"], got=k["root"], verdict=k["verdict"], band=k["band"], domain=k["domain"], **{m: v for m, v in judge(key, k).items() if m in ("right", "settled", "innocent_blamed", "fault_cleared")})


def google(seed: int, n: int) -> dict:
    """n incidents per kind of Google Cloud fault, read from the formats its own tools export."""
    rng = random.Random(seed)
    jobs = [(case, rng.randint(1, 10**6)) for case in cloud.FAMILIES for _ in range(n)]
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = list(pool.map(_cloud, jobs, chunksize=2))
    by_case = {case: dict(incidents=n, right=sum(r["right"] for r in rows if r["case"] == case), settled_wrong=sum(r["settled"] and not r["right"] for r in rows if r["case"] == case)) for case in cloud.FAMILIES}
    return dict(seed=seed, n=n, engine=court.run_info(), incidents=len(rows), right=sum(r["right"] for r in rows), right_95=wilson(sum(r["right"] for r in rows), len(rows)), cases=by_case, rows=rows)


def _called(k: dict, names: dict[str, str]) -> dict:
    """The answer with changes and jobs under the names of the key."""
    text = json.dumps(k)
    for foreign, native in names.items():
        for kind in ("change", "job"):
            text = text.replace(f"{kind}:{foreign}", f"{kind}:{native}")
    return json.loads(text)


def _short(k: dict) -> str:
    return k["error"] if "error" in k else f"{k.get('verdict')} {k.get('root')} {k.get('band')}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m bench.foreign", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["write", "compare", "google"])
    ap.add_argument("--incidents", type=Path, help="incidents built by bench.suite")
    ap.add_argument("--foreign", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--shapes", nargs="*", choices=sorted(SHAPES), default=list(SHAPES))
    ap.add_argument("--every", type=int, default=1, help="take every nth incident")
    ap.add_argument("--seed", type=int, default=1, help="google: the seed")
    ap.add_argument("--n", type=int, default=3, help="google: incidents per kind of fault")
    args = ap.parse_args(argv)
    if args.command == "google":
        found = google(args.seed, args.n)
        _json(args.out, found)
        print(f"{found['right']} of {found['incidents']} right; " + ", ".join(f"{name} {c['right']}/{c['incidents']}" for name, c in found["cases"].items()))
        return 0
    if args.incidents is None:
        ap.error(f"{args.command} needs --incidents")
    if args.command == "write":
        print(f"{write(args.incidents, args.out, args.shapes, args.every)} bundles written to {args.out}")
        return 0
    if args.foreign is None:
        ap.error("compare needs --foreign")
    found = compare(args.incidents, args.foreign)
    _json(args.out, dict(seed=json.loads((args.incidents / "index.json").read_text(encoding="utf-8"))["seed"], every=args.every, engine=court.run_info(), shapes=found))
    for name, r in found.items():
        print(f"{name:14} {r['right']:4} of {r['incidents']} right, {r['settled_right']:4} settled and right, {r['settled_wrong']:3} settled and wrong, {r['not_read']:3} not read, {len(r['different']):3} differ from the native form")
    return 0


if __name__ == "__main__":
    sys.exit(main())
