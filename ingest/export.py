"""One evidence folder for one day of a project, in the format the Court reads."""
from __future__ import annotations

import json
import re
import shutil
from datetime import date, datetime, timedelta
from fnmatch import fnmatch
from pathlib import Path, PurePosixPath

import duckdb

from guardrails.redactor import SemanticRedactor
from secant_court.bundle import quoted
from secant_court.db import connect
from secant_court.sqlguard import inspect

from . import records, warehouse
from .git_history import Commit, Git, commits, files_now
from .project import Project, ProjectError
from .sql_files import job_name, plain_sql

_CONFIG = {".yaml", ".yml", ".json", ".toml", ".ini", ".cfg", ".conf", ".properties"}
_ACCESS = ("iam", "polic", "role", "grant", "permission")
_NEVER_RUNS = re.compile(r"(^|/)(docs?|tests?|\.github|\.vscode)/|\.(md|rst|txt|png|jpe?g|svg|pdf)$|(^|/)(LICENSE|CODEOWNERS|secant\.yaml|\.git\w+|\.editorconfig)$", re.I)
_ALERT_LAG = timedelta(minutes=5)


def last_day(project: Project) -> str:
    """The newest day anything ran for, or the newest day in the report's table."""
    if project.runs is not None:
        days = [str(r.get("day"))[:10] for r in records.rows_of(project.at(project.runs))[0] if r.get("day")]
        if days:
            return max(days)
    with connect(str(project.at(project.warehouse)), read_only=True) as con:
        for name, kind in [(r[0], r[1]) for r in con.execute(f"DESCRIBE {quoted(project.report.reads)}").fetchall()]:
            if kind == "DATE" or kind.startswith("TIMESTAMP"):
                return str(con.execute(f"SELECT MAX({quoted(name)}) FROM {quoted(project.report.reads)}").fetchone()[0])[:10]
    raise ProjectError("no day given, and neither the run list nor the report's table says which one is the newest")


def export(project: Project, out: Path, day: str | None = None, at: str | None = None) -> Path:
    """Write the folder and return it. Secrets in commits, queries and logs are masked before anything is written."""
    day = day or last_day(project)
    date.fromisoformat(day)
    since = str(date.fromisoformat(day) - timedelta(days=project.history_days))
    if out.exists() and any(out.iterdir()):
        raise ProjectError(f"{out} is not empty")
    out.mkdir(parents=True, exist_ok=True)
    problems: list[str] = []
    git, mask = Git(project.at(project.repo)), SemanticRedactor()

    sql = {job_name(p): plain_sql(t) for p, t in files_now(git, project.models).items() if p.endswith(".sql")}
    if not sql:
        raise ProjectError(f"no .sql file is committed under {project.models}/")
    runs = records.runs(project, since, day, problems)
    fired = project.local(at) if at else _alert_time(project, day, runs)
    logs = records.logs(project, since, min([r["start"] for r in runs if r["day"] == day and r["start"]] + [f"{day}T00:00:00"]), fired, problems)
    history = commits(git, f"{since}T00:00:00{project.utc_offset}", f"{fired}{project.utc_offset}")
    changes = [c for commit in history for c in _changes(project, commit, set(sql) | set(project.loaders))]
    jobs = _lineage(project, sql, day)

    versions = [*sql.values(), *(c[side] for c in changes if c["kind"] == "sql" for side in ("before", "after"))]
    read = [inspect(q) for q in versions if q]
    used = None if any(r.takes_all_columns or r.verdict == "unreadable" for r in read) else {c for r in read for c in r.columns}
    tables = sorted({t for j in jobs.values() for t in (*j["inputs"], *j["outputs"])})
    copied = warehouse.copy(project.at(project.warehouse), out / "snapshot.duckdb", tables, day, project.history_days, used,
                            {project.report.reads: project.report.value} if project.report.value else {})
    problems += copied.problems
    parts = dict(jobs=jobs, sql=sql, runs=runs, changes=changes, metrics=copied.metrics, ledger=records.ledger(project, day, problems),
                 alert=dict(id=f"{project.name}-{day}", day=day, node=project.report.job, fired_at=fired, kind="other", metric=project.report.value or project.report.reads,
                            value_column=project.report.value))
    for name, value in parts.items():
        (out / f"{name}.json").write_text(json.dumps(mask.redact_payload(value), indent=1, default=str), encoding="utf-8")
    (out / "logs.jsonl").write_text("\n".join(json.dumps(mask.redact_payload(entry)) for entry in logs), encoding="utf-8")
    if readings := records.telemetry(project, f"{date.fromisoformat(day) - timedelta(days=1)}T00:00:00", fired, problems):
        (out / "telemetry.csv").write_text(mask.redact_text(readings), encoding="utf-8")
    for name, path in (("contract.json", project.contract), ("past_incidents.json", project.past_incidents)):
        if path is not None:
            shutil.copyfile(project.at(path), out / name)
    (out / "source.json").write_text(json.dumps(dict(project=project.name, day=day, head=git.text("rev-parse", "HEAD").strip()[:10], days_copied=project.history_days,
                                                     rows_copied=copied.rows, text_columns_left_out=copied.left_out, not_available=problems), indent=1), encoding="utf-8")
    return out


def _due(project: Project, day: str) -> str | None:
    when = project.report
    return f"{date.fromisoformat(day) + timedelta(days=when.due_days_later)}T{when.deadline}:00" if when.deadline else None


def _alert_time(project: Project, day: str, runs: list[dict]) -> str:
    """When a scheduled check would have looked: shortly after the day's last run, and not before the report was due."""
    moments = [t for r in runs if r["day"] == day for t in (r["start"], r["end"]) if t] + [t for t in (_due(project, day),) if t]
    return (datetime.fromisoformat(max(moments)) + _ALERT_LAG).isoformat(timespec="seconds") if moments else f"{day}T23:59:00"


def _lineage(project: Project, sql: dict[str, str], day: str) -> dict[str, dict]:
    """Read from the queries themselves: a job depends on the tables its query reads."""
    real = {name.lower(): name for name in (*sql, *(t for ts in project.loaders.values() for t in ts), project.report.reads)}
    jobs = {job: dict(inputs=sorted(real.get(t, t) for t in inspect(q).tables if t != job.lower()), outputs=[job]) for job, q in sql.items()}
    jobs |= {job: dict(inputs=[], outputs=list(tables)) for job, tables in project.loaders.items()}
    jobs[project.report.job] = dict(inputs=[project.report.reads], outputs=[], deadline=_due(project, day))
    for job, meta in jobs.items():
        shared = project.shared.get(job)
        meta.update(region=shared and shared.region, api=shared and shared.api, account=shared and shared.account)
    return jobs


def _changes(project: Project, commit: Commit, jobs: set[str]) -> list[dict]:
    """One record per file: a commit may hold one bad edit among good ones."""
    found = []
    for path, before, after in commit.files:
        folder, suffix = f"{project.models}/", PurePosixPath(path).suffix.lower()
        is_query = path.startswith(folder) and suffix == ".sql"
        before, after = (plain_sql(before), plain_sql(after)) if is_query else (before or "", after or "")
        if before == after or _NEVER_RUNS.search(path):
            continue
        kind = ("sql" if before and after else "deploy") if is_query else "permission" if any(w in path.lower() for w in _ACCESS) else "config" if suffix in _CONFIG else "deploy"
        reaches = next((stated for pattern, stated in project.files.items() if fnmatch(path, pattern)), None)
        found.append(dict(at=project.local(commit.at), kind=kind, target=job_name(path) if is_query else path if reaches else _named_job(path, before, after, jobs) or path,
                          reaches=reaches or [],
                          summary=commit.summary, before=before if is_query else _difference(before, after), after=after if is_query else _difference(after, before),
                          file=path, commit=commit.id))
    return [dict(id=commit.id if len(found) == 1 else f"{commit.id}-{i}", **c) for i, c in enumerate(found, 1)]


def _difference(text: str, other: str, lines: int = 40) -> str:
    """The lines of a file that the other version does not have: a config file can be long, the edit is not."""
    known = set(other.splitlines())
    return "\n".join([line for line in text.splitlines() if line not in known][:lines])


def _named_job(path: str, before: str, after: str, jobs: set[str]) -> str | None:
    """The job a file belongs to: named in its path, or in the lines that changed."""
    edited = f"{_difference(before, after)}\n{_difference(after, before)}"
    return next((j for text in (path, edited) for j in sorted(jobs, key=len, reverse=True) if j in text), None)
