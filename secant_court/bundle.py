"""The evidence of one incident, read once from its folder, cleaned, and never written to.

Every string is redacted as it is loaded. A malformed record is left out and reported, never guessed at and never a crash.
The data snapshot is attached READ_ONLY with file and network access switched off."""
from __future__ import annotations

import re
from pathlib import Path

import duckdb

from guardrails.injection_guard import is_injection, may_instruct
from guardrails.redactor import SemanticRedactor

from . import clean, paths, telemetry
from .db import connect
from .context import RunContext
from .files import read_json, read_json_lines
from .say import num
from .sqlguard import inspect
from .status import normalise
from .words import norm_ts

WHOLE_TYPES = {"BIGINT", "INTEGER", "HUGEINT", "SMALLINT", "TINYINT", "UBIGINT", "UINTEGER", "UHUGEINT", "USMALLINT", "UTINYINT"}
NUMBER_TYPES = {"DOUBLE", "DECIMAL", "FLOAT", "REAL", *WHOLE_TYPES}
_HOLD_DAYS = ("DATE", "TIMESTAMP", "VARCHAR", "ENUM")
_FREE_TEXT = ("message", "summary", "description")


UNITS = (100.0, 1000.0, 1_000_000.0, 0.01, 0.001, 0.000001)  # cents, thousands, millions, and the other way round
SAME_UNIT, UNIT_DAYS = 0.02, 7
OTHER_COLUMNS = 12  # so many further numbers of a report are looked at when the alert does not name its own


def _times(factor: float) -> str:
    return f"{factor:,.0f} times" if factor > 1 else f"one {round(1 / factor):,}th of"


class BundleError(ValueError):
    """The folder cannot be investigated at all, with the reason in plain words."""


def quoted(name: str) -> str:
    return '"' + str(name).replace('"', '""') + '"'


def day_of(column: str) -> str:
    """SQL for the calendar day of a date, a timestamp or an ISO text column."""
    return f"LEFT(CAST({quoted(column)} AS VARCHAR), 10)"


def is_number(sql_type: str) -> bool:
    return str(sql_type).split("(")[0].strip().upper() in NUMBER_TYPES


def is_whole(sql_type: str) -> bool:
    return str(sql_type).strip().upper() in WHOLE_TYPES


class Bundle:
    def __init__(self, path: str | Path, redactor: SemanticRedactor | None = None, ctx: RunContext | None = None) -> None:
        self.path = Path(path)
        self.redactor, self.ctx = redactor or SemanticRedactor(), ctx or RunContext()
        self.flags: list[str] = []
        self.evidence: list[dict] = []
        self.memo: dict = {}
        self.scan_queries = 0
        self._db: duckdb.DuckDBPyConnection | None = None
        self._ancestors: dict[str, set[str]] = {}
        before = self.redactor.replacements
        self._load()
        self._scan_source_data()
        self._find_the_column_the_alert_is_about()
        self._read_the_ledger_in_the_reports_unit()
        self.masked = self.redactor.replacements - before

    # reading the folder -----------------------------------------------------
    def _read(self, name: str, default):
        value, problem = read_json(self.path / name, default)
        if problem:
            self.flags.append(problem)
        return value

    def _records(self, name: str) -> list[dict]:
        rows = self._read(name, [])
        for row in rows:
            if not isinstance(row, dict):
                self.flags.append(f"malformed record ignored in {name}: {self.redactor.redact_text(str(row))[:60]}")
        return [r for r in rows if isinstance(r, dict)]

    def _load(self) -> None:
        self.alert = self._read("alert.json", {})
        if missing := [f for f in ("id", "day", "node", "fired_at") if not self.alert.get(f)]:
            raise BundleError(f"alert.json is missing or incomplete: {', '.join(missing)}")
        if wrong := [f for f, fits in (("id", clean.text), ("node", clean.names), ("day", clean.is_day), ("fired_at", clean.moment)) if not fits([self.alert[f]] if f == "node" else self.alert[f])]:
            raise BundleError(f"alert.json holds no usable value for: {', '.join(wrong)}")
        self.alert |= {f: clean.number(self.alert[f]) for f in ("observed", "expected") if f in self.alert}
        if not isinstance(self.alert.get("kind"), str) or not self.alert["kind"].strip():
            seen, expected = self.alert.get("observed"), self.alert.get("expected")
            differs = seen is not None and expected is not None and seen != expected
            self.alert["kind"] = "value_mismatch" if differs else "other"
            self.flags.append(f"Missing or invalid alert kind. Using {self.alert['kind']} based on available values.")
        jobs = self._read("jobs.json", {})
        self.jobs = {str(j): clean.job(m) for j, m in (jobs.items() if isinstance(jobs, dict) else ()) if isinstance(m, dict)}
        if self.alert["node"] not in self.jobs:
            self.flags.append("the alerted report is not in the lineage map")
            self.jobs[self.alert["node"]] = clean.job({})
        self.metrics = clean.metrics(self._read("metrics.json", {}), self.flags)
        self.sql = {j: self.redactor.redact_text(q) for j, q in self._read("sql.json", {}).items() if isinstance(q, str)}
        self._read_what_the_queries_read()
        self.ledger = clean.ledger(self._read("ledger.json", {}), self.flags)
        self.contract = self.redactor.redact_payload(self._read("contract.json", {}))
        self.past = [{**p, **{f: clean.text(p.get(f)) for f in ("id", "summary", "signature") if f in p}} for p in self._records("past_incidents.json")]
        self.used_by = self._load_users()
        self.runs, self.changes, self.logs = self._load_runs(), self._load_changes(), self._load_logs()
        self.alert["fired_at"] = norm_ts(self.alert["fired_at"])
        if self.alert.get("expected") is None and self.alert["day"] in self.ledger:
            self.alert["expected"] = self.ledger[self.alert["day"]]
        self._clean_free_text()
        self._writers: dict[str, list[str]] = {}
        for job, meta in self.jobs.items():
            for table in meta["outputs"]:
                self._writers.setdefault(table, []).append(job)

    def read_too_early(self, path: set[str], day: str) -> list[tuple[str, str, str]]:
        """(writer, reader, table) where a job on this path read a table before its writer had started that day, and on earlier days it was the other way round."""
        started: dict[tuple[str, str], str] = {}
        for run in self.runs:
            if run["start"]:
                started[run["job"], run["day"]] = max(run["start"], started.get((run["job"], run["day"]), ""))

        def late(writer: str, reader: str, on: str) -> bool:
            return started.get((writer, on), "") > started.get((reader, on), "~")
        days = {r["day"] for r in self.runs if r["day"] < day}
        return [(w, r, t) for r in sorted(path) for t in self.jobs[r]["inputs"] for w in self.producers(t) if w != r and late(w, r, day) and not any(late(w, r, d) for d in days)]

    def _read_what_the_queries_read(self) -> None:
        """The map may lack a link that a stored query shows: a job reads every table its query names. Only tables that another job of the map writes count."""
        written = {t.lower(): (t, job) for job, meta in self.jobs.items() for t in meta["outputs"]}
        for job, query in self.sql.items():
            if job not in self.jobs:
                continue
            known = {t.lower() for t in (*self.jobs[job]["inputs"], *self.jobs[job]["outputs"])}
            for name in sorted(inspect(query).tables & set(written) - known):
                table, writer = written[name]
                if writer != job:
                    self.jobs[job]["inputs"].append(table)
                    self.flags.append(f"the job map doesn't say that {job} reads {table}; its query does, so the link was added")

    def _find_the_column_the_alert_is_about(self) -> None:
        """A report often holds several numbers, and an alert that gives one does not always say which. The first number stands for it only when it is that
        number. Otherwise the one column that says exactly what the alert says is meant, or the one that agreed with the ledger on the healthy days."""
        day, shown = self.alert["day"], self.alert.get("observed")
        if self.alert.get("value_column") or shown is None or not self.has_snapshot:
            return
        agrees = lambda a, b: a is not None and b is not None and abs(a - b) <= max(0.0051, 1e-7 * abs(b))
        past = [d for d in sorted(self.ledger) if d < day][-UNIT_DAYS:]
        try:
            for table in self.jobs[self.alert["node"]]["inputs"]:
                at = self.day_column(table, day)
                first = self.number_column(table, at) if at else None
                if not first or agrees(self.day_total(table, day), shown):
                    return
                others = [n for n, t in self.columns(table) if is_number(t) and n not in (at, first)][:OTHER_COLUMNS]
                same = [n for n in others if agrees(self.day_total(table, day, n), shown)]
                how = f"it alone says {num(shown)} for {day}, as the alert does"
                if not same and len(past) >= 3 and not any(agrees(self.day_total(table, d), self.ledger[d]) for d in past):
                    same = [n for n in others if all(agrees(self.day_total(table, d, n), self.ledger[d]) for d in past)]
                    how = f"it alone agreed with the ledger on the last {len(past)} healthy days"
                if len(same) == 1:
                    self.alert["value_column"] = same[0]
                    self.flags.append(f"the alert doesn't say which number of {table} it means: {same[0]} is taken, because {how}")
                    return
        except duckdb.Error:  # the scan before this has said that the snapshot can't be read
            return

    def _read_the_ledger_in_the_reports_unit(self) -> None:
        """A ledger kept in cents, or in thousands, says the same as the report in another unit. Healthy days show it: the two differ by the same
        power of ten every day. The day's own ledger number alone in another unit shows against its past, while the report stands where it usually
        does. A report that itself jumps by a hundred stays a fault: its own past says so."""
        day, inputs = self.alert["day"], self.jobs[self.alert["node"]]["inputs"]
        if not self.has_snapshot or not any(d < day for d in self.ledger):
            return
        try:
            shown = {d: v for d in [*[d for d in sorted(self.ledger) if d < day][-UNIT_DAYS:], day] if (v := next((x for t in inputs if (x := self.day_total(t, d)) is not None), None))}
        except duckdb.Error:  # the scan before this has said that the snapshot can't be read
            return
        past = [d for d in shown if d < day and self.ledger[d] and shown[d]]
        if len(past) < 3:
            return
        ratios = sorted(self.ledger[d] / shown[d] for d in past)
        factor = next((u for u in UNITS if all(abs(r / u - 1) <= SAME_UNIT for r in ratios)), None)
        stated = self.alert.get("expected")
        same = stated is not None and self.ledger.get(day) is not None and abs(stated - self.ledger[day]) <= SAME_UNIT * abs(self.ledger[day])
        if factor:
            self.ledger = {d: v / factor for d, v in self.ledger.items()}
            said = f"the ledger is {_times(factor)} the report on every one of the last {len(past)} healthy days: it is kept in another unit, and is read in the report's"
        elif all(abs(r - 1) <= SAME_UNIT for r in ratios) and day in shown and self.ledger.get(day):
            usual, middle = sorted(shown[d] for d in past)[len(past) // 2], sorted(self.ledger[d] for d in past)[len(past) // 2]
            factor = next((u for u in UNITS if 0.5 <= self.ledger[day] / middle / u <= 2), None) if 0.5 <= shown[day] / usual <= 2 else None
            if not factor:
                return
            self.ledger[day] /= factor
            said = f"the ledger's number for {day} is about {_times(factor)} what it usually is, while the report is at its usual level: it is taken to be in another unit"
        else:
            return
        if same:
            self.alert["expected"] = self.ledger[day]
        self.flags.append(said)
        self.cite("metric", dict(ledger_unit=said, factor=factor))

    def last_start(self, job: str, day: str) -> str:
        return max((r["start"] for r in self.runs if r["job"] == job and r["day"] == day and r["start"]), default="")

    def forget_the_ledger(self) -> None:
        """For the ablation study: the same evidence without any independent number to hold the report against."""
        self.ledger, self.alert["expected"] = {}, None
        self.contract.pop("expected_sql", None)

    def _load_runs(self) -> list[dict]:
        runs = []
        for r in self._records("runs.json"):
            if not clean.names([r.get("job")]) or not clean.is_day(r.get("day")):
                self.flags.append(f"malformed run record ignored: {self.redactor.redact_text(str(r))[:60]}")
                continue
            self.jobs.setdefault(r["job"], clean.job({}))
            runs.append({**r, "error": self.redactor.redact_text(str(r.get("error") or "")), "status": normalise(r.get("status")),
                         "start": clean.moment(r.get("start"))})
        return runs

    def _load_users(self) -> dict[str, list[str]]:
        """Which jobs use a part of the platform, from a service catalogue or from the person who was asked. An empty list says that none does."""
        given = self._read("used_by.json", {})
        if not isinstance(given, dict):
            self.flags.append("used_by.json is not a list of parts with the jobs that use them, and was ignored")
            return {}
        found = {}
        for part, jobs in given.items():
            known = [j for j in clean.names(jobs) if j in self.jobs] if isinstance(jobs, list) else []
            if isinstance(jobs, list) and (known or not jobs):
                found[str(part)] = known
            else:
                self.flags.append(f"used_by.json names no known job for {self.redactor.redact_text(str(part))[:60]}, so it was ignored")
        return found

    def _load_changes(self) -> list[dict]:
        changes = []
        for c in self._records("changes.json"):
            if not clean.text(c.get("id")) or not clean.moment(c.get("at")):
                self.flags.append(f"malformed change record ignored: {self.redactor.redact_text(str(c))[:60]}")
                continue
            changes.append({**c, **{f: clean.text(c[f]) or None for f in ("before", "after", "file", "commit") if f in c}, **({"reaches": clean.names(c["reaches"])} if c.get("reaches") else {}),
                            "id": clean.text(c["id"]), "summary": str(c.get("summary") or ""), "target": clean.text(c.get("target")), "kind": clean.text(c.get("kind")) or "unknown", "at": clean.moment(c["at"])})
        return changes

    def _load_logs(self) -> list[dict]:
        records, broken = read_json_lines(self.path / "logs.jsonl")
        logs = [{**r, "msg": self.redactor.redact_text(str(r.get("msg") or "")), "ts": clean.moment(r.get("ts")),
                 "node": clean.text(r.get("node")), "level": clean.text(r.get("level")) or "INFO"} for r in records]
        if broken:
            self.flags.append(f"{broken} unreadable log line(s) ignored")
        self._flag_logs(logs)
        return logs

    def _flag_logs(self, logs: list[dict]) -> None:
        by_node: dict[str, list[tuple[str, int]]] = {}
        planted = {i for i, entry in enumerate(logs) if is_injection(entry["msg"])}
        hinted = {i for i, entry in enumerate(logs) if may_instruct(entry["msg"])}
        self.flags += [f"log {i} on {logs[i]['node']}: instruction-like text ignored" for i in sorted(planted)]
        for i, entry in enumerate(logs):
            by_node.setdefault(entry["node"], []).append((entry["ts"], i))
        for node, items in by_node.items():
            items.sort(key=lambda x: x[0])
            for (t1, i1), (t2, i2) in zip(items, items[1:]):
                if t1[:16] == t2[:16] and (i1 in hinted or i2 in hinted) and not planted & {i1, i2} and is_injection(f"{logs[i1]['msg']} {logs[i2]['msg']}"):
                    self.flags.append(f"logs {i1}+{i2} on {node}: instruction split across lines ignored")

    def _clean_free_text(self) -> None:
        """Commit messages, ticket text and alert text are data too."""
        texts = [(f"commit {c['id']} {f}", c, f) for c in self.changes for f in ("summary", "before", "after")]
        texts += [(f"ticket {p.get('id')}", p, "summary") for p in self.past]
        texts += [("alert text", self.alert, f) for f in _FREE_TEXT]
        for where, record, name in texts:
            if isinstance(record.get(name), str):
                record[name] = self.redactor.redact_text(record[name])
                if is_injection(record[name]):
                    self.flags.append(f"{where}: instruction-like text ignored")

    def _scan_source_data(self, per_column: int = 500) -> None:
        """Look at text values in the snapshot: flag planted instructions, count secret-like values. Values never leave unredacted."""
        if not self.has_snapshot:
            return
        try:
            with self.con() as c:
                columns = c.execute("SELECT table_name, column_name FROM duckdb_columns() WHERE database_name='snap' AND data_type='VARCHAR'").fetchall()
                self.scan_queries += 1 + len(columns)
                for table, column in columns:
                    values = c.execute(f"SELECT DISTINCT {quoted(column)} FROM snap.main.{quoted(table)} "
                                       f"WHERE {quoted(column)} IS NOT NULL LIMIT {per_column}").fetchall()
                    if any(is_injection(v) for (v,) in values):
                        self.flags.append(f"source data {table}.{column}: instruction-like text ignored")
                    for (value,) in values:
                        self.redactor.redact_text(value)
        except duckdb.Error as exc:
            self.flags.append(f"the data snapshot could not be scanned: {self.redactor.redact_text(str(exc).splitlines()[0])[:120]}")

    @property
    def spans(self) -> list[paths.Span]:
        """One record for each service's part in a request. Only names, times and status numbers are read."""
        if "spans" not in self.memo:
            records, broken = read_json_lines(self.path / paths.FILE)
            found = [paths.span(r) for r in records]
            self.memo["spans"] = [s for s in found if s]
            if lost := broken + found.count(None):
                self.flags.append(f"{lost} unreadable span(s) ignored")
        return self.memo["spans"]

    @property
    def telemetry(self) -> telemetry.Telemetry | None:
        """Readings of services and jobs over time, when the folder holds them."""
        file = self.path / telemetry.FILE
        if "telemetry" not in self.memo:
            self.memo["telemetry"] = None
            try:
                self.memo["telemetry"] = telemetry.read(file) if file.exists() else None
            except (OSError, ValueError) as exc:
                self.flags.append(f"{telemetry.FILE} could not be read: {self.redactor.redact_text(str(exc))[:120]}")
        return self.memo["telemetry"]

    # evidence and lineage ---------------------------------------------------
    def cite(self, kind: str, detail) -> str:
        eid = f"E{len(self.evidence) + 1}"
        self.evidence.append(dict(id=eid, kind=kind, detail=self.redactor.redact_payload(detail)))
        return eid

    def producers(self, table: str) -> list[str]:
        return self._writers.get(table, [])

    def ancestors(self, job: str) -> set[str]:
        if job not in self._ancestors:
            seen, stack = set(), [job]
            while stack:
                for table in self.jobs.get(stack.pop(), {}).get("inputs", []):
                    for writer in self.producers(table):
                        if writer not in seen:
                            seen.add(writer)
                            stack.append(writer)
            self._ancestors[job] = seen
        return self._ancestors[job]

    def depth(self, job: str) -> int:
        return len(self.ancestors(job))

    def clock(self, job: str | None, day: str) -> str:
        """When this job ran for that day: the moment the clock is stopped at for a replay."""
        run = next((r["start"] for r in self.runs if r["job"] == job and r["day"] == day and r["start"]), None)
        return run or (self.alert["fired_at"] if day == self.alert["day"] else f"{day}T{str(self.alert['fired_at'])[11:19] or '00:00:00'}")

    def of_incident(self, ts: str) -> bool:
        """Written on the day itself, or while the day's runs were at work: many pipelines process a day after midnight."""
        if ts[:10] == self.alert["day"]:
            return True
        if "first start" not in self.memo:
            self.memo["first start"] = min((r["start"] for r in self.runs if r["day"] == self.alert["day"] and r["start"]), default=None)
        return bool(self.memo["first start"]) and self.memo["first start"] <= ts <= self.alert["fired_at"]

    # the snapshot -----------------------------------------------------------
    @property
    def has_snapshot(self) -> bool:
        return (self.path / "snapshot.duckdb").exists()

    def con(self) -> duckdb.DuckDBPyConnection:
        """A separate read-only session on the one attached snapshot. Without a snapshot an empty stand-in is used,
        so tests that need data report NOT_TESTABLE instead of failing. Times with a zone are read in UTC, wherever this runs."""
        if self._db is None:
            db = connect(config={"threads": 2, "memory_limit": "1GB"})
            if self.has_snapshot:
                db.execute(f"ATTACH '{str(self.path / 'snapshot.duckdb').replace(chr(39), chr(39) * 2)}' AS snap (READ_ONLY)")
            else:
                db.execute("ATTACH ':memory:' AS snap")
            db.execute("SET temp_directory = ''")
            db.execute("SET python_enable_replacements = false")
            db.execute("SET enable_external_access = false")
            db.execute("SET lock_configuration = true")
            self._db = db
        session = self._db.cursor()
        session.execute("USE snap")
        return session

    def close(self) -> None:
        if self._db is not None:
            self._db.close()
            self._db = None

    def __enter__(self) -> Bundle:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def tables(self) -> set[str]:
        if "tables" not in self.memo:
            with self.con() as c:
                self.memo["tables"] = {r[0] for r in c.execute("SELECT table_name FROM duckdb_tables() WHERE database_name = 'snap'").fetchall()}
        return self.memo["tables"]

    def columns(self, table: str) -> list[tuple[str, str]]:
        """[(name, type)] of a snapshot table, or nothing when the snapshot does not hold it."""
        key = ("columns", table)
        if key not in self.memo:
            if table not in self.tables():
                self.memo[key] = []
            else:
                with self.con() as c:
                    self.memo[key] = [(r[0], r[1]) for r in c.execute(f"DESCRIBE {quoted(table)}").fetchall()]
        return self.memo[key]

    def days_held(self, table: str) -> dict[str, set[str]]:
        """The calendar days in each column. One look at the table answers this for every day; numbers cannot hold a day."""
        key = ("days", table)
        if key not in self.memo:
            names = [n for n, t in self.columns(table) if t.startswith(_HOLD_DAYS)]
            found: tuple = ()
            if names and self.ctx.spend():
                lists = ", ".join(f"LIST(DISTINCT {day_of(n)}) FILTER (WHERE {day_of(n)} LIKE '____-__-__')" for n in names)
                with self.con() as c:
                    found = c.execute(f"SELECT {lists} FROM {quoted(table)}").fetchone()
            self.memo[key] = {n: set(days or ()) for n, days in zip(names, found)}
        return self.memo[key]

    def day_column(self, table: str, day: str) -> str | None:
        """The first column that holds this day."""
        return next((n for n, days in self.days_held(table).items() if day in days), None)

    def has_no_days(self, table: str) -> bool:
        """A reference table: it is in the snapshot, and none of its columns holds dates."""
        names = [n for n, _ in self.columns(table)]
        key = ("no days", table)
        if names and key not in self.memo and self.ctx.spend():
            dated = " OR ".join(f"regexp_matches(CAST({quoted(n)} AS VARCHAR), '^[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}')" for n in names)
            with self.con() as c:
                self.memo[key] = not c.execute(f"SELECT COUNT(*) FROM {quoted(table)} WHERE {dated}").fetchone()[0]
        return self.memo.get(key, False)

    def number_column(self, table: str, besides: str | None) -> str | None:
        """The column the alert is about when it names one, else the first number."""
        numbers = [n for n, t in self.columns(table) if is_number(t) and n != besides]
        if wanted := self.alert.get("value_column"):  # the alert names its column: another column is another number, never a stand-in
            return next((n for n in numbers if n == wanted), None)
        return next(iter(numbers), None)

    def key_columns(self, table: str, day: str) -> list[str]:
        """What makes a row one row: the first column that never repeats within an earlier day, else all columns together."""
        key = ("key", table, day)
        if key not in self.memo:
            names, at = [n for n, _ in self.columns(table)], self.day_column(table, day)
            self.memo[key] = names
            if at and self.ctx.spend():
                repeats = ", ".join(f"COUNT({quoted(n)}) = COUNT(*) AND COUNT(DISTINCT ({quoted(n)}, {day_of(at)})) = COUNT(*)" for n in names)
                with self.con() as c:
                    unique = c.execute(f"SELECT COUNT(*), {repeats} FROM {quoted(table)} WHERE {day_of(at)} < ?", [day]).fetchone()
                if unique[0]:
                    self.memo[key] = next(([n] for n, one in zip(names, unique[1:]) if one and n != at), names)
        return self.memo[key]

    def day_total(self, table: str, day: str, column: str | None = None) -> float | None:
        """The report's own number for a day, read from the table that feeds it."""
        day_col = self.day_column(table, day)
        number = column or self.number_column(table, day_col) if day_col else None
        if not number or not self.ctx.spend():
            return None
        with self.con() as c:
            total, rows = c.execute(f"SELECT CAST(SUM({quoted(number)}) AS DOUBLE), COUNT(*) FROM {quoted(table)} WHERE {day_of(day_col)} = ?", [day]).fetchone()
        return None if rows > 1 and not_addable(number) else total


_NOT_ADDED = re.compile(r"(^|_)(avg|average|mean|median|rate|ratio|pct|percent|percentage|share|per)(_|$)", re.I)


def not_addable(column: str) -> bool:
    """A mean, a rate or a share per row cannot be added up into the day's number: two regions' averages summed are no average."""
    return bool(_NOT_ADDED.search(column))
