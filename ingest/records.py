"""Run lists, logs and ledgers in the formats schedulers and finance teams export. What cannot be read is counted and reported."""
from __future__ import annotations

import csv
import io
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from .project import Project, ProjectError

LARGEST = 50_000_000
LINES_PER_JOB = 400
_LINE = re.compile(r"^(?P<ts>\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d)?\S*)\s+\[?(?P<level>DEBUG|INFO|NOTICE|WARN(?:ING)?|ERROR|CRITICAL|FATAL)\]?\s+\[?(?P<node>[\w.\-]+)\]?\s*[:|\-]?\s*(?P<msg>.*)$")
_LEVEL = {"WARNING": "WARN", "CRITICAL": "ERROR", "FATAL": "ERROR", "NOTICE": "INFO"}


def _text(path: Path) -> str:
    if path.stat().st_size > LARGEST:
        raise ProjectError(f"{path.name} is larger than {LARGEST // 1_000_000} MB")
    return path.read_bytes().decode("utf-8-sig", "replace")


def rows_of(path: Path) -> tuple[list[dict], int]:
    """(records, unreadable ones) from .json, .jsonl or .csv."""
    text = _text(path)
    if path.suffix == ".csv":
        return [dict(r) for r in csv.DictReader(io.StringIO(text))], 0
    if path.suffix == ".json":
        try:
            raw = json.loads(text)
        except ValueError as exc:
            raise ProjectError(f"{path.name} is not valid JSON") from exc
        raw = raw if isinstance(raw, list) else [raw]
        return [r for r in raw if isinstance(r, dict)], sum(not isinstance(r, dict) for r in raw)
    good, bad = [], 0
    for line in filter(str.strip, text.splitlines()):
        try:
            entry = json.loads(line)
        except ValueError:
            entry = None
        if isinstance(entry, dict):
            good.append(entry)
        else:
            bad += 1
    return good, bad


def runs(project: Project, since: str, until: str, problems: list[str]) -> list[dict]:
    if project.runs is None:
        problems.append("no run list: which jobs failed or ran late is not known")
        return []
    records, bad = rows_of(project.at(project.runs))
    found = []
    for r in records:
        if not r.get("job") or not r.get("day"):
            bad += 1
        elif since <= str(r["day"])[:10] <= until:
            found.append(dict(job=str(r["job"]), day=str(r["day"])[:10], status=str(r.get("status") or ""), start=project.local(r.get("start")),
                              end=project.local(r.get("end")), error=str(r.get("error") or "")))
    if bad:
        problems.append(f"{bad} run record(s) without a job or a day were left out")
    return found


def logs(project: Project, since: str, day_starts: str, until: str, problems: list[str]) -> list[dict]:
    """Warnings and errors of every copied day, and all lines of the last day's runs. Times are full moments, not dates."""
    found, unreadable = [], 0
    for path in project.logs:
        file = project.at(path)
        for one in sorted(p for p in file.rglob("*") if p.suffix in (".log", ".jsonl", ".txt")) if file.is_dir() else [file]:
            if one.suffix == ".jsonl":
                records, bad = rows_of(one)
            else:
                matches = [_LINE.match(line) for line in _text(one).splitlines() if line.strip()]
                records, bad = [m.groupdict() for m in matches if m], sum(m is None for m in matches)
            unreadable += bad
            for r in records:
                level = str(r.get("level") or "INFO").upper()
                ts, level = project.local(r.get("ts")), _LEVEL.get(level, level)
                if since <= ts <= until and (ts >= day_starts or level in ("WARN", "ERROR")):
                    found.append(dict(ts=ts, node=str(r.get("node") or ""), level=level, msg=str(r.get("msg") or "")))
    if unreadable:
        problems.append(f"{unreadable} log line(s) have no time, level and job and were left out")
    kept: dict[str, int] = {}
    short = []
    for entry in sorted(found, key=lambda e: (e["level"] != "INFO", e["ts"]), reverse=True):  # errors first, newest first
        kept[entry["node"]] = kept.get(entry["node"], 0) + 1
        if kept[entry["node"]] <= LINES_PER_JOB:
            short.append(entry)
    return sorted(short, key=lambda e: e["ts"])


def telemetry(project: Project, since: str, until: str, problems: list[str]) -> str | None:
    """The readings of the last days on the project's clock, as text for telemetry.csv."""
    if project.telemetry is None:
        return None
    rows = csv.reader(io.StringIO(_text(project.at(project.telemetry))))
    head, out, bad = next(rows, []), io.StringIO(), 0
    if "time" not in head:
        problems.append("the telemetry file has no column named time and was left out")
        return None
    kept, at = csv.writer(out, lineterminator="\n"), head.index("time")
    kept.writerow(head)
    for row in rows:
        moment = _moment(project, row[at]) if len(row) == len(head) else ""
        bad += not moment
        if moment and since <= moment <= until:
            kept.writerow([moment if i == at else value for i, value in enumerate(row)])
    if bad:
        problems.append(f"{bad} telemetry row(s) could not be read and were left out")
    return out.getvalue()


def _moment(project: Project, text: str) -> str:
    """ISO text, or seconds since 1970."""
    return project.local(datetime.fromtimestamp(float(text), timezone.utc)) if re.fullmatch(r"\d{9,11}(\.\d+)?", text.strip()) else project.local(text)


def ledger(project: Project, until: str, problems: list[str]) -> dict[str, float]:
    if project.ledger is None:
        problems.append("no ledger: there is no independent number to hold the report against")
        return {}
    records, bad = rows_of(project.at(project.ledger))
    found = {}
    for r in records:
        day, value = (list(r.values()) + [None, None])[:2] if "day" not in r else (r["day"], r.get("value"))
        try:
            found[str(day)[:10]] = float(value)
        except (TypeError, ValueError):
            bad += 1
    if bad:
        problems.append(f"{bad} ledger record(s) without a number were left out")
    return {d: v for d, v in found.items() if d <= until}
