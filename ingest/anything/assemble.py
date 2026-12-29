"""From records of any shape to the evidence folder that the engine reads. Everything assumed on the way is written down with it."""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from functools import cached_property
from pathlib import Path
from typing import Any

from guardrails.redactor import SemanticRedactor
from secant_court.replay import near
from secant_court.say import listed

from ..project import ProjectError
from . import lines, meaning, spans
from .columns import learn
from .entities import Entities
from .graph import Graph
from .measurements import Measured
from .recognise import Said, is_query, kind_of
from .references import by_source, report_days, settle
from .rows import column_with, copy_rows, shown_number, tables_in
from .sources import Record, manifest, open_all
from .times import is_day, moment

_ENDED_WELL = re.compile(r"\b(succeeded|success|successfully|completed|finished|done)\b", re.I)
_STATED = re.compile(r"\b(expected|should be|ledger|reference|usually|normally|baseline|observed|actual|got|found|reported|shows?|received|is only|now)\b\D{0,24}?(?<![\d\-/:])(\d[\d,]*(?:\.\d+)?)(?![\d\-/:]|\.\d)", re.I)
_SHOULD = {"expected", "should be", "ledger", "reference", "usually", "normally", "baseline"}
_LINES_KEPT = 5_000


def plain(text: str) -> list[str]:
    """The lines of a note without the marks of its headings and lists."""
    return [x for line in text.splitlines() if (x := re.sub(r"^[#>*\-\s]+|[*_`]{2,}", "", line).strip())] or [text.strip()]


_LAYERS = {"raw", "stg", "staging", "int", "fct", "fact", "dim", "mart", "ingest", "load", "loader", "extract", "import", "sync", "fetch", "build", "etl", "elt", "job", "task", "dag", "daily", "hourly", "run", "table", "tbl", "data", "pipeline", "process"}
_OTHER_SIDE = re.compile(r"(?:https?://|\b(?:from|to|by|at|on|reach|reaching|host|call(?:ing)?|contact(?:ing)?)\s+[\"'(]*(?=[\w-]*api[\w-]*\.|[\w.-]+\.(?:com|net|org|io|dev|cloud|app|partner|internal|co|ai|in|eu|local)\b))([a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)+)", re.I)
_REFUSED = re.compile(r"\b(?:401|403|denied|forbidden|permissions?|unauthori[sz]ed)\b", re.I)
_WAITING = re.compile(r"\b(?:unacked|unacknowledged|undelivered|backlog|queue (?:depth|length|size)|(?:consumer )?lag|(?:pending|waiting|oldest)[\w ]{0,20} messages?)\b", re.I)


def _first_name(text: str) -> str:
    """ingest_payments for "ingest_payments failed": a name with an underscore or a hyphen that begins a line speaks for itself."""
    m = re.match(r"([a-z][a-z0-9]*(?:[_-][a-z0-9]+)+)(?=[\s:])", text)
    return m.group(1) if m else ""


def _telling(errors: list[dict], job: str) -> str:
    """The first error that says more than that the job failed."""
    says = lambda e: len(re.findall(r"\w+", e["msg"].lower().replace(job.lower(), ""))) > 3
    return next((e["msg"] for e in errors if says(e)), errors[0]["msg"] if errors else "")


def _numbered(text: str) -> str:
    """PR-812 for "PR #812 merged"."""
    m = re.search(r"\b(PR|MR|CHG|CL)[\s#-]*(\d+)\b", text)
    return f"{m.group(1)}-{m.group(2)}" if m else ""


_REPEATS = {"count", "repeat", "repeats", "repeated", "repeat_count", "occurrences", "times_seen"}


def _repeated(s: Said) -> dict[str, int]:
    """How often a line was written, where the log says so instead of writing it again and again."""
    times = next((v for k, v in s.record.value.items() if k.rpartition(".")[2].lower() in _REPEATS and isinstance(v, int) and not isinstance(v, bool)), 1)
    return dict(count=times) if times > 1 else {}


class NotAnIncident(ValueError):
    """Nothing in the bundle can be investigated, with the reason in plain words."""


def read_any(path: str | Path, out: str | Path) -> Path:
    """Write the evidence folder for whatever is at this path, and return it."""
    return _Reading(Path(path)).write(Path(out))


class _Reading:
    def __init__(self, path: Path) -> None:
        if not path.exists():
            raise NotAnIncident(f"{path} does not exist")
        self.path, self.found, self.entities, self.mask = path, open_all(path), Entities(), SemanticRedactor()
        self.graph, self.assumed, self.missing = Graph(self.entities), [], []
        self.of: dict[str, list[Said]] = {}
        self.unused: Counter[str] = Counter()
        self.wrote_rows: list[tuple[str, str, float]] = []
        self._sort()
        self.entities.rows_of([*tables_in(self.found.databases), *(name.rpartition("/")[2] for name in self.found.tables)])
        for service in sorted({s["service"] for s in self.found.spans if s.get("service")}):  # the services the requests name are known things: a change can name one
            self.entities.add(service)
        self.log, self.commits, self.stories = self._read_texts()
        self._read_graph()
        self.alert = self._pick_alert()
        self.fired = self._fired()
        self.runs = self._runs()
        self._connect()
        self.day = self._day()

    # sorting -------------------------------------------------------------------------------------------------------------------------------
    def _sort(self) -> None:
        names = self._names_used()
        groups: dict[tuple[str, ...], list[Record]] = {}
        for record in self.found.records:
            groups.setdefault(record.where, []).append(record)
        learned = {where: learn(records, names.__contains__) for where, records in groups.items()}
        for where, fields in learned.items():
            if fields:
                self.assumed.append(f"in {'/'.join(where)}, by their values: {listed([f'{name} is the {role.replace('_', ' ')}' for name, role in fields.items()])}")
        for record in self.found.records:
            s = Said(record, learned[record.where])
            kind = kind_of(s)
            if kind == "config" or (kind is None and s.place == "config"):
                self.found.settings["/".join(s.where)] = record.value
            elif kind is None:
                self.unused["/".join(s.where)] += 1
            else:
                self.of.setdefault(kind, []).append(s)
        for name, rows in list(self.found.tables.items()):
            if _a_known_tables_own_rows(name, rows, names):  # auditor A1: the report itself, a row a day, is no list of measurements about it
                held = set(name.split("/"))
                self.of["metric"] = [s for s in self.of.get("metric", []) if set(s.where) != held]
                self.assumed.append(f"{name} holds the rows of a table that the records name, and is read as that table")
            elif self.unused.get(name, 0) < len(rows) / 2:
                self.found.tables.pop(name)
            elif meaning.place(tuple(name.split("/"))) in (None, "data"):
                self.unused.pop(name, None)
        if answers := self.of.pop("answer", []):
            self.assumed.append(f"{len(answers)} record(s) look like the answer to this incident ({listed(sorted({'/'.join(s.where) for s in answers}))}) and were not used")

    def _names_used(self) -> set[str]:
        """Names of jobs and tables that some field or key of the bundle states as such."""
        names = {r.named for r in self.found.records if r.named} | set(self.found.queries)
        for s in map(Said, self.found.records):
            names |= {v for v in s.all("job", "table") if isinstance(v, str)} | set(s.many("upstream", "downstream", "outputs"))
        return names

    def _read_texts(self) -> tuple[list[lines.Line], list[lines.Commit], list[tuple[str, tuple[str, ...]]]]:
        log, commits, stories = [], [], []
        for text, where in self.found.texts:
            place = meaning.place(where)
            if place != "answer" and not lines.is_diff(text) and not is_query(text) and (rest := self.graph.read_text(text)) != text:
                text = rest
                if not any(meaning.is_sentence(x) for x in rest.splitlines()):
                    continue
            if place == "answer":
                self.assumed.append(f"{'/'.join(where)} looks like the answer to this incident and was not used")
            elif lines.is_git_log(text):
                commits += lines.commits(text)
            elif lines.is_diff(text):
                commits.append(lines.Commit("", None, " ".join(where[-2:-1]).replace("_", " "), lines.files_in(text), text))
            elif (place == "log" or place != "alert" and lines.is_log(text)) and (found := lines.log_lines(text, where)):
                log += found
            elif is_query(text):
                self.found.queries[where[-1]] = text
            elif place == "lineage" and "\n" not in text.strip() and len(where) > 1 or place == "lineage" and all(re.fullmatch(r"[\w.\-:/ ]+", x) for x in text.splitlines()):
                self.graph.read_neighbours(where[-1], [x.strip() for x in re.split(r"[\n,]", text) if x.strip()], where)
            else:
                events, releases = lines.report_events(text, where)
                log.extend(events)
                commits.extend(releases)
                if events or releases:
                    self.assumed.append(f"Read UTC timestamps against the single report date in {'/'.join(where)}")
                stories.append((text.strip(), where))
        return log, commits, stories

    def _read_graph(self) -> None:
        for s in self.of.get("node", []):
            self.graph.read_node(s)
        self.found.queries = {**self.graph.queries, **self.found.queries}
        for s in self.of.get("edge", []):
            self.graph.read_edge(s)
        for s in self.of.get("sql", []):
            if query := s.sql:
                name = s.text("job", "table", "name", "service") or s.named or s.where[-1]
                self.found.queries[name] = query
        for name, query in self.found.queries.items():
            self.graph.read_query(name, query)
        if self.found.queries and not self.graph.known:
            self.missing.append("the tables that the queries read could not be told")

    # the alert -----------------------------------------------------------------------------------------------------------------------------
    def _pick_alert(self) -> Said | None:
        """The one record the investigation starts from: marked as primary, else standing first in the bundle, else the most severe."""
        found = self.of.get("alert", [])
        rank = {name: i for i, name in enumerate(meaning.NAMES["severities"])}

        def order(s: Said) -> tuple:
            first = any(v is True for k, v in s.record.value.items() if k.rpartition(".")[2] in ("primary", "is_primary", "main"))
            return not first, not s.when("fired", "start", "time"), s.place not in ("alert", None), len(s.where), rank.get(meaning.severity(s.get("level")) or "", 9)
        best = min(found, key=order, default=None)
        if best is None and (known := next((s for s in self.of.get("log", []) if s.place == "alert"), None)):
            best = known
        return best

    def _fired(self) -> str:
        if self.alert and (at := self.alert.when("fired", "start", "time", "day")):
            return at
        for text, where in self._notes():
            if at := next((m for x in lines.STAMP.findall(text) if ":" in x and (m := moment(x))), None):
                self.assumed.append(f"the time of the alert was read from {'/'.join(where)}")
                return at
        moments = [x.ts for x in self.log] + [at for kind in ("run", "log", "change", "metric") for s in self.of.get(kind, []) if (at := s.when("end", "time", "start", "day"))]
        moments += [c.at for c in self.commits if c.at]
        if self.found.samples and not moments:
            moments.append(datetime.fromtimestamp(max(t for t, _, _ in self.found.samples), timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"))
        if not moments:
            raise NotAnIncident(f"nothing in {self.path.name} says when something happened: no alert, run, log line or change with a time was found. Provide a date and UTC timestamp, including the clock offset if known")
        self.assumed.append("no alert with a time was found; the last recorded moment is taken as the time of the alert")
        return max(moments)

    def _day(self) -> str:
        """The day the incident is about: stated by the alert, or the last day the jobs ran for."""
        if self.alert and (at := self.alert.when("day")):
            return at[:10]
        if not self.alert and (stated := [d for text, _ in self._notes() for d in lines.STAMP.findall(text) if ":" not in d and d <= self.fired]):
            day = stated[-1][:10]
            if self.runs and all(r["guessed"] for r in self.runs) and day == str(date.fromisoformat(max(r["day"] for r in self.runs)) - timedelta(days=1)):
                self._about_the_day_before()
            return day
        days = [r["day"] for r in self.runs if r["start"] <= self.fired]
        day = max(days) if days and not any(r["guessed"] for r in self.runs) else self.fired[:10]
        measured = {at[:10] for s in self.of.get("metric", []) for at in ([s.when("day") or s.when("time") or ""], s.days)[bool(s.days)] if at}
        measured |= {day for days in by_source(self.of.get("reference", []), [], []).values() for day in days}
        before = str(date.fromisoformat(day) - timedelta(days=1))
        if measured and max(measured) == before:
            self.assumed.append(f"the measurements end on {before}, so the runs of {day} are taken to be about {before}")
            self._about_the_day_before()
            return before
        return day

    def _about_the_day_before(self) -> None:
        for r in self.runs:
            if r["guessed"]:
                r["day"] = str(date.fromisoformat(r["day"]) - timedelta(days=1))

    def _notes(self) -> list[tuple[str, tuple[str, ...]]]:
        """Prose about the incident itself, the notes that say so first."""
        return sorted(((t, w) for t, w in self.stories if meaning.place(w) in ("alert", None)), key=lambda x: meaning.place(x[1]) is None)

    def _node(self) -> str:
        """The report or job the alert is about, as the dependency map calls it."""
        s, jobs = self.alert, self.graph.jobs()
        told = [v for v in s.all("table", "job", "service", "name", "metric") if isinstance(v, str)] if s else []
        told += [text for text, _ in self._notes()] if not s else []
        words = " ".join(filter(None, [*(self._alert_text() if s else ()), *(told if not s else ())]))
        named = [n for v in told if (n := self.entities.find(v))] + self.entities.named_in(words)
        if named:
            node = max(dict.fromkeys(named), key=lambda n: (n in named[:1], len(self._above(n, jobs)))) if s and self.entities.find(next(iter(told), "")) else max(dict.fromkeys(named), key=lambda n: len(self._above(n, jobs)))
            return next((j for j, m in jobs.items() if node in m["outputs"]), node)
        failed = [r["job"] for r in self.runs if r["status"] == "FAILED"]
        stated = s.text("table", "job", "service") if s else ""
        if stated:
            return self.graph.add(stated)
        ends = self.graph.sinks()
        node = max(failed or ends or [""], key=lambda n: len(self._above(n, jobs)))
        if not node:
            node = self.graph.add("report")
        self.assumed.append(f"the alert names no known job or table; {node} is taken as the place it was seen")
        return node

    @staticmethod
    def _above(node: str, jobs: dict[str, dict]) -> set[str]:
        writer = {t: j for j, m in jobs.items() for t in m["outputs"]}
        seen, todo = set(), [writer.get(node, node)]
        while todo:
            for table in jobs.get(todo.pop(), {}).get("inputs", ()):
                if (job := writer.get(table, table)) not in seen:
                    seen.add(job)
                    todo.append(job)
        return seen

    def _alert_text(self) -> list[str]:
        """What the alert says. A field that gives the cause away is left out and mentioned."""
        s = self.alert
        said = [str(v) for v in s.all("title", "message", "error") if isinstance(v, str)] if s else []
        return list(dict.fromkeys(said))

    # runs and logs -------------------------------------------------------------------------------------------------------------------------
    def _owner(self, s: Said, text: str = "") -> str | None:
        """Which known job or table a record is about."""
        for value in s.all("job", "table", "service", "name"):
            if isinstance(value, str) and (known := self.entities.find(value)):
                return known
        if s.named and (known := self.entities.find(s.named)):
            return known
        return next(iter(self.entities.named_in(text)), None)

    def _stated(self, s: Said) -> str:
        return s.text("job", "table", "service", "name") or s.named or ""

    def _runs(self) -> list[dict]:
        out = []
        for s in self.of.get("run", []):
            job, state = self._owner(s) or self._stated(s), s.state
            start, stated = s.when("start", "fired", "time", "end"), s.when("day")
            if not (start or stated) and (in_id := lines.STAMP.search(s.text("id"))):  # scheduled__2026-12-20
                stated = moment(in_id.group(0))
            if not job or not (start or stated):
                self.unused["/".join(s.where)] += 1
                continue
            error = ": ".join(dict.fromkeys(str(v).strip() for v in [*s.all("error"), *(v for k, v in s.record.value.items() if k.count(".") and "message" in meaning.roles(k) and "err" in k)] if isinstance(v, (str, int))))
            if not error and state not in (None, "SUCCESS", "SKIPPED", "RUNNING"):
                error = s.text("message", "title")
            job = self.graph.add(job)
            if (written := s.text("table")) and s.has("job"):
                self.graph.writes(job, written)
            for parent in s.many("upstream"):
                self.graph.edge(parent, job)
            self._describe(job, s)
            if query := s.sql:
                self.found.queries.setdefault(job, query)
            if (rows := next((n for k, n in s.measured.items() if meaning.measure(k) == "rows"), None)) is not None:
                self.wrote_rows.append((job, (stated or start)[:10], rows))
            out.append(dict(job=job, day=(stated or start)[:10], status=state or "UNKNOWN", start=start or f"{stated[:10]}T00:00:00", end=s.when("end") or "", error=error, guessed=not stated))
        for r in out:
            if not r["error"] and r["status"] not in ("SUCCESS", "SKIPPED"):
                r["error"] = _telling([e for e in self.entries if e["node"] == r["job"] and e["level"] == "ERROR" and r["start"] <= e["ts"] <= self.fired], r["job"])
        return out + self._runs_in_the_logs(out)

    @cached_property
    def entries(self) -> list[dict]:
        """Every log line and log record, with the job or service that wrote it."""
        out = []
        for x in self.log:
            node = self.entities.find(x.node) if x.node else None
            files = [w for w in reversed(x.where) if meaning.place((w,)) is None and w not in self.found.notes]
            node = node or next((n for w in files if (n := self.entities.find(w))), None) or next(iter(self.entities.named_in(x.msg)), None)
            out.append(dict(ts=x.ts, node=node or x.node or next(iter(files), "") or _first_name(x.msg), level=x.level, msg=x.msg))
        for s in self.of.get("log", []):
            if s is self.alert:
                continue
            text = ": ".join(dict.fromkeys(str(v).strip() for v in s.all("title", "message", "error") if isinstance(v, (str, int)) and not isinstance(v, bool)))
            level = meaning.level(s.get("level")) or ("ERROR" if s.has("error") or s.place == "timeline" and meaning.tells_a_failure(text) else "INFO")
            node = self._owner(s, text) or self._stated(s) or _first_name(text)
            if node in self.graph.parents:
                self._describe(node, s)
            out.append(dict(ts=s.when("time", "start", "fired") or "", node=node, level=level, msg=text) | _repeated(s))
        for s in self.of.get("health", []):
            out.append(dict(ts=s.when("start", "time") or self.fired, node=s.text("region") or s.text("service"), level="ERROR", msg=f"status page of the provider: {s.text('message', 'title')}"))
        pods = self.pods
        for e in out:  # a line written by a pod is a line of its service
            e["node"] = pods.get(e["node"], e["node"])
        return sorted((e for e in out if e["ts"] and e["msg"]), key=lambda e: e["ts"])

    @cached_property
    def pods(self) -> dict[str, str]:
        """Pod names in readings and log lines, and the service each is a copy of."""
        names = {c.rpartition("_")[0] for _, c, _ in self.found.samples} | {x.node for x in self.log if x.node}
        names |= {str(v) for s in self.of.get("log", []) for v in s.all("service", "pod", "container", "host", "name") if isinstance(v, str)}
        return spans.pod_names(names, {s["service"] for s in self.found.spans if s.get("service")})

    def _describe(self, job: str, s: Said) -> None:
        """Where a job runs and as whom, from any record about it."""
        for role in ("region", "account", "api", "environment"):
            if value := s.text(role):
                self.graph.about.setdefault(job, {}).setdefault(role, value)

    def _runs_in_the_logs(self, listed_runs: list[dict]) -> list[dict]:
        """A job that no run list mentions, and that wrote an error, failed; one that only wrote other lines ran."""
        known = {(r["job"], r["day"]) for r in listed_runs}
        by_run: dict[tuple[str, str, bool], list[dict]] = {}
        for e in self.entries:
            if e["node"] and (e["ts"] <= self.fired or e["node"] in self.entities.names):
                by_run.setdefault((e["node"], e["ts"][:10], e["ts"] > self.fired), []).append(e)
        out = []
        for (node, day, _), wrote in by_run.items():
            errors = [e for e in wrote if e["level"] == "ERROR"]
            if (node, day) in known or (listed_runs and not errors) or not (errors or node in self.entities.names):
                continue
            recovered = errors and any(e["ts"] > errors[-1]["ts"] and e["level"] == "INFO" and _ENDED_WELL.search(e["msg"]) for e in wrote)
            out.append(dict(job=self.graph.add(node), day=day, status="FAILED" if errors and not recovered else "SUCCESS", start=wrote[0]["ts"], end="", error=_telling(errors, node) if errors and not recovered else "", guessed=True))
        if out:
            self.assumed.append(f"{'some' if listed_runs else 'all'} runs were read from the logs: {listed(sorted({r['job'] for r in out})[:6])}")
        return out

    def _connect(self) -> None:
        """Put the alerted report and the jobs that nobody drew into the map, as far as their names allow."""
        started = {}
        for r in self.runs:
            started.setdefault(r["job"], r["start"])
        self.graph.settle(self.entities.find(next((v for v in (self.alert.all("table", "job", "service", "name") if self.alert else []) if isinstance(v, str)), "")), started)
        drawn = self.graph.known
        for job in dict.fromkeys(r["job"] for r in self.runs):
            if drawn and not self.graph.parents.get(job) and job not in self.graph.wrote and not any(job in p for p in self.graph.parents.values()):
                inside = [t for t in self.graph.parents if t != job and len(t) > 3 and re.search(rf"(?<![a-z0-9]){re.escape(meaning.spelled(t).rpartition('.')[2])}(?![a-z0-9])", meaning.spelled(job))]
                if best := max(inside, key=len, default=None):
                    self.graph.writes(job, best)
                    self.assumed.append(f"{job} is taken to write {best}, because of its name")
        ran = {r["job"] for r in self.runs}
        measured = {self._owner(s) for s in self.of.get("metric", [])} | {self.entities.find(t) for t in (*tables_in(self.found.databases), *self.found.tables)}
        self.graph.stores |= {t for t in measured if t in self.graph.parents and t not in ran}
        self.graph.stores |= {t for t, parents in self.graph.parents.items() if t not in ran and (ran - measured) & set(parents)}  # what never ran itself, directly below a job that ran, is what that job wrote
        self._place_failed_jobs(drawn)
        self.node = self._node()
        self.drawn = drawn
        jobs = self._turn_round_a_queue(self.graph.jobs())
        if drawn and self.node in jobs and not jobs[self.node]["inputs"] and len(jobs) > 1 and not any(self.node in m["inputs"] for m in jobs.values()):
            ends = [n for n in self.graph.sinks() if n != self.node]
            for end in ends:
                self.graph.edge(end, self.node)
            if ends:
                self.assumed.append(f"{self.node} is not in the dependency map; it is taken to read the last tables of the map: {listed(ends[:4])}")

    def _place_failed_jobs(self, drawn: bool) -> None:
        """A failed job that the map does not show writes the first table that is named after the same thing: ingest_payments and raw_payments."""
        jobs = self.graph.jobs()
        about = lambda name: set(re.split(r"[^a-z0-9]+", name.lower())) - _LAYERS - {""}
        for job in dict.fromkeys(r["job"] for r in self.runs if r["status"] == "FAILED"):
            if not drawn or not about(job) or self.graph.parents.get(job) or self.graph.wrote.get(job) or any(job in p for p in self.graph.parents.values()):
                continue
            alike = [t for t, m in jobs.items() if t != job and about(t) & about(job)]
            if alike:
                first = min(alike, key=lambda t: (-len(about(t) & about(job)), len(self._above(t, jobs))))
                self.graph.edge(job, first)
                self.assumed.append(f"{job} is not in the dependency map; it is taken to write {first}, because of its name")

    def _turn_round_a_queue(self, jobs: dict[str, dict]) -> dict[str, dict]:
        """Messages wait in a queue because of what reads them. So for an alert about waiting messages, the reader comes before the queue."""
        readers = [j for j, m in jobs.items() if self.node in m["inputs"]]
        if not readers or jobs.get(self.node, {}).get("inputs") or not _WAITING.search(" ".join(self._alert_text())):
            return jobs
        for j in readers:
            self.graph.parents[j].pop(self.node, None)
            self.graph.edge(j, self.node)
        self.assumed.append(f"messages wait in {self.node} because of what reads them: {listed(readers)}")
        return self.graph.jobs()

    def _name_the_other_side(self) -> None:
        """When no record says which service a job calls, its error may: "429 Too Many Requests from api.partner.com"."""
        if any(about.get("api") for about in self.graph.about.values()):
            return
        for r in self.runs:
            if r["error"] and not _REFUSED.search(r["error"]) and (m := _OTHER_SIDE.search(r["error"])):
                self._note_host(r["job"], m.group(1).lower().rstrip("."))

    def _note_host(self, job: str, host: str) -> None:
        if job in self.graph.parents and not self.entities.find(host):
            self.graph.about.setdefault(job, {}).setdefault("api", host)
            self.assumed.append(f"{job} is taken to call {host}, because its error names it")

    # changes -------------------------------------------------------------------------------------------------------------------------------
    def _changes(self) -> list[dict]:
        out: list[dict] = []
        for s in self.of.get("change", []):
            diff = "\n".join(v for v in s.all("diff") if isinstance(v, str))
            before, after = (self._side(s, role) for role in ("before", "after"))
            files = list(dict.fromkeys([*s.many("files"), *lines.files_in(diff)]))
            for part in (x for v in s.all("files") if isinstance(v, list) for x in v if isinstance(x, dict)):
                diff += "\n" + "\n".join(str(v) for k, v in part.items() if "diff" in meaning.roles(meaning.spelled(k)))
            words = list(dict.fromkeys(str(v).strip() for v in s.all("title", "message") if isinstance(v, str)))
            stated = [*(v for v in s.all("job", "table", "service", "name") if isinstance(v, str)), *s.many("reaches")]
            out.append(self._change(id=s.text("change_id") or s.text("id") or _numbered(" ".join(words)), at=s.when("time", "start", "end", "fired", "day"), text=". ".join(words), files=files, diff=diff, said=s.text("kind"), stated=stated,
                                    before=before, after=after, where="/".join(s.where), environment=s.text("environment")))
        for c in self.commits:
            out.append(self._change(id=c.id, at=c.at, text=c.summary, files=c.files, diff=c.diff, said="", stated=[], before="", after="", where=c.source))
        seen: dict[str, int] = {}
        self._whole_queries(out)
        for c in out:
            c |= {side: self.entities.query(c[side]) for side in ("before", "after") if c[side] and is_query(c[side])}
            seen[c["id"]] = seen.get(c["id"], 0) + 1
            if seen[c["id"]] > 1:
                c["id"] = f"{c['id']}-{seen[c['id']]}"
        return out

    @staticmethod
    def _side(s: Said, role: str) -> str:
        parts = [(n, s.record.value[n]) for n in s.names(role)]
        return "\n".join(str(v) if n.count(".") == 0 else f"{n.partition('.')[2]}: {v}" for n, v in parts)

    def _change(self, id: str, at: str | None, text: str, files: list[str], diff: str, said: str, stated: list[str], before: str, after: str, where: str, environment: str = "") -> dict:
        if not at:
            at = f"{self.day}T00:00:00"
            self.assumed.append(f"the change {id or text[:40] or where} has no time; it is placed at the start of {self.day}")
        only_diff = bool(diff) and not (before or after)
        if only_diff:
            before, after = lines.sides(diff)
        targets = [n for v in stated if (n := self.entities.find(v))] or [n for f in files if (n := self.entities.find(f))]
        targets = targets or [j for j, about in self.graph.about.items() if environment and about.get("environment") == environment] or self._mentioning([*stated, *files])
        targets = targets or self.entities.named_in(" ".join(files)) or self.entities.named_in(text) or self.entities.named_in(f"{before}\n{after}") or self._sharing_words(files)
        targets = list(dict.fromkeys(targets))
        jobs = [j for t in targets for j, m in self.graph.jobs().items() if t == j or t in m["outputs"]]
        kind = meaning.change_kind(said or ("sql" if is_query(before) and is_query(after) else ""), files, f"{text} {before[:300]} {after[:300]}")
        summary = text or (f"{(stated or files or ['a setting'])[0]}: {before[:80]} -> {after[:80]}" if before or after else f"change to {(files or stated or ['an unnamed file'])[0]}")
        return dict(id=re.sub(r"[^\w.\-#]+", "-", id)[:40] or "change", at=at, kind=kind,
                    target=targets[0] if targets else (stated or [Path(f).stem for f in files] or [""])[0], reaches=list(dict.fromkeys(jobs)) if len(set(jobs)) > 1 else [],
                    summary=summary[:600], before=before[:4_000] or None, after=after[:4_000] or None, file=files[0] if files else None, commit=id if re.fullmatch(r"[0-9a-f]{7,40}", id) else None,
                    diff=diff if only_diff else "")

    def _sharing_words(self, files: list[str]) -> list[str]:
        """dashboards/delivery.json belongs to refresh_delivery_dashboard: the one name that shares two words with the path."""
        words = lambda name: {w.removesuffix("s") for w in re.split(r"[^a-z0-9]+", name.lower()) if len(w) > 2}
        alike = [n for n in self.graph.parents if any(len(words(n) & words(str(Path(f).with_suffix("")))) >= 2 for f in files)]
        return alike if len(alike) == 1 else []

    def _mentioning(self, names: list[str]) -> list[str]:
        """The jobs whose own log or account names a thing that is not in the dependency map, such as a bucket or a service account."""
        for name in names:
            name = Path(name).name.lower()
            if len(name) > 5 and (jobs := [j for j, about in self.graph.about.items() if str(about.get("account", "")).lower() == name] or
                                  [e["node"] for e in self.entries if e["level"] == "ERROR" and name in e["msg"].lower() and e["node"] in self.graph.parents]):
                return jobs
        return []

    def _whole_queries(self, changes: list[dict]) -> None:
        """A diff shows only some lines of a query. The query before and after each change follows from the file as it is now, taken back one change at a time."""
        now = {name.lower(): q.strip("\n") for name, q in self.found.queries.items()}
        for c in sorted(changes, key=lambda c: c["at"], reverse=True):
            name = Path(c["file"] or "").stem.lower()
            if (diff := c.pop("diff")) and name in now and (old := lines.undone(diff, now[name])) is not None:
                c["before"], c["after"], now[name] = old, now[name], old

    # writing -------------------------------------------------------------------------------------------------------------------------------
    def write(self, out: Path) -> Path:
        if any(out.glob("*")) and not (out / "source.json").exists():
            raise NotAnIncident(f"{out} already holds other files; choose a new folder")
        out.mkdir(parents=True, exist_ok=True)
        (out / "snapshot.duckdb").unlink(missing_ok=True)
        changes, measured = self._changes(), Measured(self.entities, self.node, self.day)
        for s in self.of.get("metric", []):
            measured.read(s)
        self._name_the_other_side()
        jobs = self.graph.jobs()
        for job, day, rows in self.wrote_rows:
            if len(tables := jobs.get(job, {}).get("outputs", [])) == 1:
                measured.count(tables[0], day, rows)
        readings = self._set_aside_unplaced(measured.finish(), measured.files)
        if self.found.samples:
            self.found.samples, renamed = spans.as_services(self.found.samples, {s["service"] for s in self.found.spans if s.get("service")}, self.pods)
            if renamed:
                self.assumed.append(f"readings named after pods were read as their services: {', '.join(f'{a} as {b}' for a, b in sorted(renamed.items())[:5])}" + (" and more" if len(renamed) > 5 else ""))
            readings = spans.readings_csv(self.found.samples, readings or "")
        jobs.setdefault(self.node, dict(inputs=[], outputs=[self.node], region=None, account=None, api=None))
        if not self.drawn:
            others = [j for j in jobs if j != self.node]
            jobs[self.node]["inputs"] = [t for j in others for t in jobs[j]["outputs"]]
            if others:
                self.missing.append("a dependency map: every job in the records is treated as one that the report may depend on")
        from_rows, problems = self._rows(out, jobs)
        metrics = {t: {**from_rows.get(t, {}), **measured.tables.get(t, {})} for t in {**from_rows, **measured.tables}}
        tables = [*jobs[self.node]["outputs"], *jobs[self.node]["inputs"]]
        sources = by_source(self.of.get("reference", []), self.assumed, self.missing)
        stated = next((n for v in (self.alert.all("expected") if self.alert else []) if (n := meaning.number(v)) is not None), None)
        ledger = settle(sources, self.day, stated, report_days(out / "snapshot.duckdb", tables, self.day) if len(sources) > 1 else [], self.assumed, self.missing)
        alert = self._alert_record(ledger, out / "snapshot.duckdb", tables)
        if (shown := [t for t in jobs[self.node]["outputs"] if t in from_rows]) and "observed" not in alert and (from_rows[shown[0]].get(self.day) or {}).get("rows") and (read := shown_number(out / "snapshot.duckdb", shown[0], self.day, ledger)):
            alert["value_column"], alert["observed"] = read  # auditor A1: without this the number of a table before it stood in for the report's
            self.assumed.append(f"the alert gives no number; {shown[0]}.{read[0]} on {self.day} is taken as the number it is about")
        if "observed" in alert and shown:  # the number stands in a table of the bundle: the report reads that table, and the table is judged like every other
            alert["node"] = self.node = f"report on {shown[0]}"
            jobs[self.node] = dict(inputs=shown, outputs=[], region=None, account=None, api=None)
        runs = [{k: v for k, v in r.items() if k != "guessed"} for r in self.runs]
        if self._about_services(changes, from_rows):  # requests and service readings, and no job, table or change: the answer is a service, as in a bundle of traces and metrics
            jobs, runs = {}, []
            alert |= dict(kind="service", lineage="assumed")
            if self.alert and (began := self.alert.when("start", "fired")) and began <= alert["fired_at"]:  # an alert that says when it began (Alertmanager's startsAt): the readings from then on are the incident
                alert["started_at"] = began
            elif not self.alert and readings:  # no alert: the moment comes from the readings themselves, where one left its usual range
                self._detected(alert, readings)
            self.assumed.append("the bundle holds requests and readings of services and no runs, tables or changes: it is read as a service incident")
        for name, value in dict(jobs=jobs, runs=runs, changes=changes, metrics=metrics, ledger=ledger,
                                past_incidents=self._past(), sql=self._queries(jobs), config=self.found.settings, alert=alert, alerts=self._other_alerts()).items():
            self._put(out / f"{name}.json", value)
        entries = lines.a_share_of_every_kind(self.entries, _LINES_KEPT, alert.get("started_at") or alert["fired_at"])
        if len(entries) < len(self.entries):
            self.assumed.append(f"of {len(self.entries):,} log lines {len(entries):,} are kept: some of every kind, before and after the start, and a kept line counts for the ones like it that were left out")
        (out / "logs.jsonl").write_text("\n".join(json.dumps(self._masked(e)) for e in entries), encoding="utf-8")
        if readings:
            (out / "telemetry.csv").write_text(self._masked(readings), encoding="utf-8")
        self._whole_window(alert)
        if self.found.spans:  # names, times and status numbers only: nothing a request said is kept
            (out / "traces.jsonl").write_text("\n".join(json.dumps(s) for s in sorted(self.found.spans, key=lambda s: (s["start"], s["trace"]))) + "\n", encoding="utf-8")
        self._put(out / "manifest.json", manifest(self.found))
        left = [f"{name}: {n} record(s) that fit no known kind" for name, n in self.unused.most_common(8) if n]
        self._put(out / "source.json", dict(read=self.path.name, understood={k: len(v) for k, v in sorted(self.of.items())} | {"log lines": len(self.log), "commits": len(self.commits), "queries": len(self.found.queries), "spans": len(self.found.spans), "readings": len(self.found.samples)},
                                            assumed=list(dict.fromkeys([*self.found.assumed, *self.assumed, *measured.assumed])), not_used=[*self.found.not_read, *left], left_over=sum(self.unused.values()), not_available=[*self.missing, *problems]))
        return out

    def _whole_window(self, alert: dict) -> None:
        """A file too large to hold was thinned; around the alert nothing is thinned: that part is read again in full with the file's index."""
        from .stream import KEPT_BYTES, read_range
        began = alert.get("started_at") or alert["fired_at"]
        clock = lambda text: datetime.fromisoformat(text).replace(tzinfo=timezone.utc).timestamp()
        start, end = moment(clock(began) - 1800), moment(clock(alert["fired_at"]) + 900)
        for name, what in self.found.streamed.items():
            if what["shape"] not in ("requests", "readings") or not (file := self._real(name)):
                continue
            window = read_range(file, what["index"], start, end)
            if len(window) > 4 * KEPT_BYTES:
                self.assumed.append(f"{name}: the half hour before the alert is itself too large to hold; it stays thinned")
                continue
            text = window.decode("utf-8", "replace")
            if what["shape"] == "readings":
                self.found.samples += spans.prometheus_text(text)
            elif got := spans.spans_in([json.loads(x) for x in text.splitlines() if x.strip()]):
                self.found.spans += got[1]
            kept = {(s["trace"], s["service"], round(s["start"], 4), round(s["seconds"], 4)): s for s in self.found.spans}
            self.found.spans = list(kept.values())
            what["window_read_in_full"] = self.found.files[name]["window_read_in_full"] = [start, end]

    def _real(self, name: str) -> Path | None:
        file = self.path / name if self.path.is_dir() else self.path
        return file if file.is_file() else None

    def _detected(self, alert: dict, readings: str) -> None:
        from secant_court.detect import from_csv, quiet
        from secant_court.paths import moment as seconds
        from secant_court.paths import span
        found, loud = from_csv(readings), True
        if found is None:
            lines = [(seconds(e["ts"]), e["node"], e["level"], e["msg"], e.get("count", 1)) for e in self.entries if e["ts"] and e["node"]]
            found, loud = quiet(readings, [s for r in self.found.spans if (s := span(r))], lines), False
        if found is None:
            alert["summary"] = alert["description"] = "no alert, and no reading left its usual range"
            self.assumed.append("no alert was found, and no reading of any service left its usual range")
            return
        at = moment(found.at)
        said = f"{found.node}: {found.measure} left its usual range" if loud else f"{found.node}: more {found.measure} than before"
        alert |= dict(fired_at=at, started_at=at, summary=said, description=f"{said} ({found.how_far:.0f} times its usual spread)" if loud else said)
        self.assumed.append(f"no alert was found; the time of the incident is when {f"{found.node}'s {found.measure} first left its usual range" if loud else f'{found.node} first showed more {found.measure} than before'}")

    def _set_aside_unplaced(self, readings: str | None, files: dict[str, set[str]] | None = None) -> str | None:
        """Report 6: an extra file can add evidence, never take away what the others say. Beside requests of services, a table of readings over
        time (a time column and numbers) is not data that a job wrote, and readings of a name that no request, log line or alert knows can't be
        placed: both are listed as unused instead of changing what kind of incident this is or who is named."""
        known = {s["service"] for s in self.found.spans if s.get("service")}
        if not known:
            return readings
        known |= {e["node"] for e in self.entries if e.get("node") and (e.get("level") in ("WARN", "ERROR") and str(e.get("msg") or "").strip() or _words(e.get("msg")))} | ({self.node} if self.node else set())
        # a log line that says something, at any level (review R2: a service without traces still writes its own lines), not a row of numbers read as one
        for name, rows in list(self.found.tables.items()):
            if _readings_shaped(rows):
                del self.found.tables[name]
                self.found.not_read.append(f"{name}: readings in another layout that could not be placed beside the others: not used")
        if self.found.samples:
            from secant_court.telemetry import split_name
            owner_files: dict[str, set[str]] = {}
            for n, where in self.found.sample_files.items():
                owner_files.setdefault(split_name(n)[0], set()).update(where)
            beside = {f for o, fs in owner_files.items() if o in known for f in fs}  # review R2: files that also hold a known service
            unplaced = sorted({split_name(n)[0] for _, n, _ in self.found.samples} - known - set(self.pods) - {o for o, fs in owner_files.items() if fs & beside})
            if unplaced and len(unplaced) < len({split_name(n)[0] for _, n, _ in self.found.samples}):
                self.found.samples = [x for x in self.found.samples if split_name(x[1])[0] not in unplaced]
                self.found.not_read.append(f"readings of {', '.join(unplaced[:5])}: no request, log line or alert names {'them' if len(unplaced) > 1 else 'it'}, so they can't be placed: not used")
        if readings:
            from secant_court.telemetry import split_name
            head, *body = readings.splitlines()
            cols = head.split(",")
            files = files or {}
            beside = {f for o, fs in files.items() if o in known for f in fs}  # review R2: a service without traces, read in the same file as known ones, stays
            keep = [i for i, c in enumerate(cols) if i == 0 or split_name(c)[0] in known or split_name(c)[0] in self.pods or files.get(split_name(c)[0], set()) & beside]
            if len(keep) < len(cols):
                gone = sorted({split_name(cols[i])[0] for i in range(1, len(cols)) if i not in keep})
                self.found.not_read.append(f"readings of {', '.join(gone[:5])}: no request, log line or alert names {'them' if len(gone) > 1 else 'it'}, so they can't be placed: not used")
                pick = lambda line: ",".join(v for i, v in enumerate(line.split(",")) if i in keep)
                readings = "\n".join([pick(head), *(pick(x) for x in body)]) + "\n" if len(keep) > 1 else None
        return readings

    def _about_services(self, changes: list[dict], rows: dict) -> bool:
        """Requests or service readings, and no job run, table or copy of data. A list of changes (deploys, settings) does not make it a data
        incident: every company has one. The changes are kept and weighed against the place the evidence points to."""
        # Wide metrics supplement log-derived job failures. Switching to service mode
        # would discard those runs and their error evidence.
        if self.runs and not self.found.spans and any(f.get("kind") == "service readings" for f in self.found.files.values()):
            return False
        return bool(self.found.spans or self.found.samples) and not (rows or self.found.databases or self.found.tables or self.of.get("run"))

    def _masked(self, value: Any) -> Any:
        return self.mask.redact_text(value) if isinstance(value, str) else self.mask.redact_payload(value)

    def _put(self, file: Path, value: Any) -> None:
        file.write_text(json.dumps(self._masked(value), indent=1, default=str), encoding="utf-8", newline="\n")

    def _queries(self, jobs: dict[str, dict]) -> dict[str, str]:
        return {job: self.entities.query(q) for name, q in self.found.queries.items() if (job := self.entities.find(name) or name) in jobs}

    def _rows(self, out: Path, jobs: dict[str, dict]) -> tuple[dict[str, dict], list[str]]:
        """Rows in the bundle become the copy a replay runs on, and are measured by day."""
        if not self.found.tables and not self.found.databases:
            return {}, []
        known = {t for m in jobs.values() for t in (*m["inputs"], *m["outputs"])}
        try:
            return copy_rows(self.found, lambda name: found if (found := self.entities.find(name)) in known else name.rpartition("/")[2], out / "snapshot.duckdb", self.day)
        except ProjectError as exc:
            return {}, [str(exc)]

    def _past(self) -> list[dict]:
        out = []
        for i, s in enumerate(self.of.get("past", []), 1):
            words = [str(v) for v in s.all("title", "message", "answer", "fix") if isinstance(v, str)]
            out.append(dict(id=s.text("id", "change_id") or f"past-{i}", summary="; ".join(dict.fromkeys(words)), signature=s.text("signature", "error") or s.text("title", "message")))
        for text, where in self.stories:
            if meaning.place(where) == "past":
                error = re.search(r"^\W*(?:error|signature|symptom)s?\W*:\s*(.+)$", text, re.I | re.M)
                out.append(dict(id=where[-1], summary=" ".join(x for x in plain(text) if x != where[-1])[:600], signature=error.group(1).strip() if error else plain(text)[0]))
        return out

    def _other_alerts(self) -> list[dict]:
        out = []
        for i, s in enumerate(self.of.get("alert", []), 1):
            at = s.when("fired", "start", "time")
            node = self.node if s is self.alert else self._owner(s, s.text("title", "message"))
            if at and node:
                out.append(dict(id=self._alert_id(s, i), fired_at=at, node=node, day=self.day))
        return out if len(out) > 1 else []

    def _alert_id(self, s: Said | None, i: int = 1) -> str:
        return (s.text("id") if s else "") or (self.path.stem if i == 1 else f"{self.path.stem}-{i}")

    def _alert_record(self, ledger: dict, snapshot: Path, tables: list[str]) -> dict:
        s, words = self.alert, self._alert_text()
        if s is None:
            words = [text for text, _ in self._notes()][:1] or [f"{r['job']}: {r['error']}" for r in self.runs if r["error"] and r["day"] == self.day][:1]
        if s is not None and s.has("answer"):
            self.assumed.append("the alert record has a field that looks like the answer to this incident; it was not used")
        words = [x for w in words for x in plain(w)]
        words.sort(key=lambda x: x.count(" ") < 3)  # a line that says something comes before a heading
        text = " ".join(words)
        numbers = {word.lower(): meaning.number(n) for word, n in _STATED.findall(text)}
        observed = next((n for v in (s.all("observed", "value") if s else []) if (n := meaning.number(v)) is not None), None)
        observed = observed if observed is not None else next((n for w, n in numbers.items() if w not in _SHOULD), None)
        usual = next((n for v in (s.all("baseline", "expected") if s else []) if (n := meaning.number(v)) is not None), None)
        usual = usual if usual is not None else next((n for w, n in numbers.items() if w in _SHOULD), None)
        title = words[0].splitlines()[0][:200] if words else f"incident on {self.node}"
        kind = meaning.alert_kind(text)
        if kind == "other" and observed is not None and usual is not None:
            kind = "unusual_level" if near(observed, usual, 1e-6) else "value_mismatch"
        record = dict(id=self._alert_id(s), day=self.day, node=self.node, fired_at=self.fired, kind=kind, metric=s.text("metric") if s else "", severity=(meaning.severity(s.get("level")) if s else None) or "HIGH",
                      summary=title, description="\n".join(words[1:])[:2_000] or title, observed=observed, usual=usual, source=s.text("service") if s else "", lineage="stated" if self.drawn else "assumed")
        if ledger.get(self.day) is not None:
            record["expected_from"] = "the reference totals in the bundle"
        if observed and snapshot.exists():
            record["value_column"] = column_with(snapshot, tables, self.day, observed)
        return {k: v for k, v in record.items() if v not in (None, "")}


def _words(msg) -> bool:
    """A log line in words: three words of letters, not a row of numbers and names."""
    return len(re.findall(r"\b[A-Za-z]{3,}\b", str(msg or ""))) >= 3


def _a_known_tables_own_rows(name: str, rows: list[dict], names: set[str]) -> bool:
    """A file named after a table that a run, a query or the alert names, with a day in every row and numbers that are not measurements of a table
    (a row count, a mean, a share of duplicates). Days and not moments: readings of a service come many times a day."""
    stem = Path(name).stem.lower()
    if len(rows) < 3 or meaning.place(tuple(name.split("/"))) not in (None, "data", "lineage") or stem not in {str(n).rpartition(".")[2].lower() for n in names}:
        return False
    fields = [k for k in rows[0] if k]
    days = [k for k in fields if all(is_day(r.get(k)) for r in rows)]
    numbers = [k for k in fields if k not in days and all(_number(r.get(k)) for r in rows if r.get(k) not in (None, ""))]
    return bool(days and numbers) and not any(meaning.measure(k) or meaning.roles(meaning.spelled(k)) & {"value", "metric", "expected", "observed", "baseline", "status"} for k in fields if k not in days)


def _readings_shaped(rows: list[dict]) -> bool:
    """A table whose rows are moments: one column of times, the rest numbers (or one name column and numbers)."""
    if len(rows) < 3 or not isinstance(rows[0], dict):
        return False
    cols = list(rows[0])
    timeish = [c for c in cols if re.search(r"time|^ts$|date|^at$|stamp|epoch", str(c), re.I)]
    numeric = [c for c in cols if c not in timeish and all(_number(r.get(c)) for r in rows[:20] if r.get(c) not in (None, ""))]
    named = [c for c in cols if c not in timeish and c not in numeric]
    if len(cols) <= _RUN_TABLE_WIDTH and any(_RUN_WORDS.fullmatch(str(c).strip().lower()) for c in cols):
        return False  # desk T7: a narrow table with a whole heading such as exit_code, attempt or job_name is a table of job runs, not readings
        # (report 11: a heading that only holds such a word, like a service called "billing-job", says nothing; nor does a wide table)
    return bool(timeish) and len(numeric) >= 1 and len(named) <= 1


_RUN_WORDS = re.compile(r"exit([ _-]?(code|status))?|attempts?([ _-]?(count|number|no))?|retr(y|ies)([ _-]?count)?|runtime([ _-]?(s|ms|seconds|secs))?|run[ _-]?id|"
                        r"job([ _-]?(id|name))?|batch([ _-]?(id|name|size))?|rows[ _-]?(read|written|loaded|in|out)|records[ _-]?(read|written)", re.I)
_RUN_TABLE_WIDTH = 10  # a table of job runs has a handful of columns; a readings file has one for each service and measure


def _number(value: Any) -> bool:
    try:
        float(str(value))
        return True
    except ValueError:
        return False
