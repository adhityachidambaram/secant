"""Checks run in the background. Every step is stored as it happens, so a page can follow a run live or read it later.

Two kinds of run: `check` looks at one business day and investigates when something is off; `verify` looks at the same day again after a person
has carried out the approved plan outside Secant. Both only read the project."""
from __future__ import annotations

import json
import logging
import shutil
import sqlite3
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb

from agent.graph import run_secant
from guardrails.injection_guard import shown_all
from guardrails.redactor import SemanticRedactor
from ingest.__main__ import check
from ingest.anything import read_any
from ingest.export import export, last_day
from ingest.project import ProjectError, load_project
from schemas.approval_package import ApprovalPackage
from schemas.reasoning_trace import ReasoningTrace
from secant_court.files import read_json
from secant_court.verify import FIXED, NOT_FIXED, verify
from tools.evidence_folder import load_bundle

from . import breakdown, desk
from .database import Database, now
from .handed_in import EXAMPLES, is_live
from .knowledge import remember
from .picture import draw, signal
from .review import Refused, package_of
from .security import AuditLog, Person
from .settings import Settings

log = logging.getLogger("secant.service")
ITSELF = "secant"
CUT_OFF = "the service stopped while this was running; start it again"
TRIES = 3
MOST_WAITING = 50  # more than this would make everybody wait for an hour and hide that something floods the service
_CHECKABLE_AFTER = ("approved", "fixed", "not_fixed")
_AFTER = {FIXED: "fixed", NOT_FIXED: "not_fixed"}


class Runner:
    def __init__(self, db: Database, settings: Settings, audit: AuditLog) -> None:
        self.db, self.settings, self.audit = db, settings, audit
        self._pool = ThreadPoolExecutor(settings.workers, thread_name_prefix="secant-run")
        self._stopping = threading.Event()

    def start(self) -> None:
        """A run cut off by a stop is closed as failed, never shown as still running; runs that only waited are taken up again."""
        with self.db.write() as con:
            con.execute("UPDATE runs SET state = 'failed', message = ?, finished_at = ? WHERE state = 'running'", [CUT_OFF, now()])
            waiting = [r["id"] for r in con.execute("SELECT id FROM runs WHERE state = 'queued' ORDER BY id")]
        for run_id in waiting:
            self._pool.submit(self._run, run_id)
        if self.settings.watch_seconds:
            threading.Thread(target=self._watch, name="secant-watch", daemon=True).start()

    def aside(self, what: Callable, *given: object) -> None:
        """Something slow that is no run of its own takes its turn among them."""
        self._pool.submit(what, *given)

    def stop(self) -> None:
        self._stopping.set()
        self._pool.shutdown(wait=True, cancel_futures=True)

    # asking for a run ------------------------------------------------------------------------------------------------------------------
    def check(self, project_id: int, day: str | None, person: Person | None) -> int:
        return self._ask("check", project_id, None, day, person)

    def verify(self, incident: str, person: Person) -> int:
        with self.db.read() as con:
            row, package = package_of(con, incident)
            project_id, day, file = con.execute("SELECT i.project_id, i.day, p.file FROM incidents i JOIN projects p ON p.id = i.project_id WHERE i.id = ?", [incident]).fetchone()
        if not is_live(file):
            raise Refused(409, "these files were handed in; there is no live platform behind them to read again")
        if row["status"] not in _CHECKABLE_AFTER:
            raise Refused(409, "the plan has to be approved, and carried out by a person, before its result can be checked")
        if not (package.court or {}).get("verification"):
            raise Refused(409, "this package planned no checks")
        return self._ask("verify", project_id, incident, day, person)

    def _ask(self, kind: str, project_id: int, incident: str | None, day: str | None, person: Person | None) -> int:
        try:
            with self.db.write() as con:
                project = con.execute("SELECT name FROM projects WHERE id = ?", [project_id]).fetchone()
                if project is None:
                    raise Refused(404, "no such project")
                if con.execute("SELECT COUNT(*) FROM runs WHERE state = 'queued'").fetchone()[0] >= MOST_WAITING:
                    raise Refused(429, f"{MOST_WAITING} investigations are waiting already; try again when some have ended")
                run_id = con.execute("INSERT INTO runs (kind, project_id, incident_id, day, started_by, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                                     [kind, project_id, incident, day, person and person.id, now()]).lastrowid
                self.audit.add(con, person.name if person else ITSELF, f"{kind} started", incident or project["name"], run=run_id, day=day)
        except sqlite3.IntegrityError as exc:
            raise Refused(409, "this project is already being looked at; wait for that run to end") from exc
        self._pool.submit(self._run, run_id)
        return run_id

    # one run ---------------------------------------------------------------------------------------------------------------------------
    def _run(self, run_id: int) -> None:
        with self.db.write() as con:
            if not con.execute("UPDATE runs SET state = 'running' WHERE id = ? AND state = 'queued'", [run_id]).rowcount:
                return
            run = dict(con.execute("SELECT r.*, p.name AS project, p.file FROM runs r JOIN projects p ON p.id = r.project_id WHERE r.id = ?", [run_id]).fetchone())
        folder, keep = self.settings.data / "evidence" / f"run-{run_id}", False
        try:
            state, message, keep = (self._check if run["kind"] == "check" else self._verify)(run, folder)
        except (ProjectError, ValueError, OSError, duckdb.Error) as exc:
            state, message = "failed", self._plain(exc, run)
        except Exception:  # whatever broke, the run must end, and the reader must learn that nothing was decided
            log.exception("run stopped", extra=dict(run=run_id))
            state, message = "failed", f"stopped by an internal error; the log has the details under run {run_id}"
        if not keep:
            shutil.rmtree(folder, ignore_errors=True)
        with self.db.write() as con:
            con.execute("UPDATE runs SET state = ?, message = ?, finished_at = ? WHERE id = ?", [state, message, now(), run_id])
            self.audit.add(con, ITSELF, f"{run['kind']} ended", run["incident_id"] or run["project"], run=run_id, state=state)

    def _check(self, run: dict, out: Path) -> tuple[str, str, bool]:
        """How the run ended, that in words, and whether a stored package needs the copied evidence."""
        if is_live(run["file"]):
            self._tell(run["id"], dict(stage="read", action="copying the day's rows, queries, commits, runs and logs, read-only"))
            folder, found, alert = check(run["file"], out, run["day"])
            self._sorted(run["id"], lambda: breakdown.of_evidence(folder, None, "project"))
            day = json.loads((folder / "source.json").read_text(encoding="utf-8"))["day"]
        else:
            self._tell(run["id"], dict(stage="read", action="reading the files that were handed in"))
            given = Path(run["file"])
            try:
                folder = self._court_folder(given, out)
            except Exception as exc:
                why = self._plain(exc, run) if isinstance(exc, ValueError) else "these files stopped the reader; the log has the details"
                self._sorted(run["id"], lambda: breakdown.of_refused(given, why))
                raise
            self._sorted(run["id"], lambda: breakdown.of_evidence(folder, given, "practice" if given.is_relative_to(EXAMPLES) else "files"))
            found, alert = None, read_json(folder / "alert.json", {})[0]
            day = str(alert["day"])
        with self.db.write() as con:
            con.execute("UPDATE runs SET day = ? WHERE id = ?", [day, run["id"]])
        if found is not None:
            self._tell(run["id"], dict(stage="scan", action="looked at every table and the report", found=[f"{f.where}: {f.why}" for f in found]))
        if alert is None:
            return "quiet", f"{day}: nothing unusual", False
        self._tell(run["id"], dict(stage="signal", action="the number that is wrong", **signal(folder)))
        package, trace, state = run_secant(load_bundle(folder), listen=lambda step: self._tell(run["id"], step), level=self.settings.level)
        evidence = json.dumps({k: v.model_dump(mode="json") for k, v in state.evidence_store.items()})
        picture = json.dumps(draw(folder, package), default=str)
        with self.db.write() as con:
            incident, version, new = self._store(con, run, day, package, trace, evidence, picture)
        return "incident", f"{day}: {'waits for a person to decide' if new else f'the same answer as version {version}, so there is nothing new to decide'}", new

    def _store(self, con: sqlite3.Connection, run: dict, day: str, package: ApprovalPackage, trace: ReasoningTrace, evidence: str, picture: str) -> tuple[str, int, bool]:
        """A new version only when the answer changed, or when the last one was turned down. An approval is never undone by the same answer."""
        incident, court = f"{run['project']}-{day}", package.court or {}
        last = con.execute("SELECT i.version, i.status, p.plan_hash FROM incidents i JOIN packages p ON p.incident_id = i.id AND p.version = i.version WHERE i.id = ?", [incident]).fetchone()
        con.execute("UPDATE runs SET incident_id = ? WHERE id = ?", [incident if last else None, run["id"]])
        if last and last["plan_hash"] == package.plan_hash and last["status"] in ("waiting", "approved", "fixed"):
            return incident, last["version"], False
        version = last["version"] + 1 if last else 1
        about = dict(status="waiting", version=version, headline=package.diagnosis.root_cause_summary, severity=package.observe.severity, band=package.diagnosis.confidence_band.value,
                     verdict=court.get("verdict", "NOT_RUN"), root=court.get("root"), updated_at=now())
        if last:
            con.execute(f"UPDATE incidents SET {', '.join(f'{k} = ?' for k in about)} WHERE id = ?", [*about.values(), incident])
        else:
            about |= dict(id=incident, project_id=run["project_id"], day=day, opened_at=now())
            con.execute(f"INSERT INTO incidents ({', '.join(about)}) VALUES ({', '.join('?' * len(about))})", list(about.values()))
            desk.number(con, incident)
            con.execute("UPDATE runs SET incident_id = ? WHERE id = ?", [incident, run["id"]])
        con.execute("INSERT INTO packages VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [incident, version, run["id"], package.plan_hash, package.model_dump_json(), evidence, trace.model_dump_json(), picture, now()])
        self.audit.add(con, ITSELF, "package stored", incident, version=version, plan_hash=package.plan_hash)
        if last:
            desk.tell(con, incident, f"A new investigation gave another answer, version {version}.")
        return incident, version, True

    @staticmethod
    def _court_folder(path: Path, out: Path) -> Path:
        """The files as they are when they already are an evidence folder, else what the reader makes of them."""
        alert = read_json(path / "alert.json", {})[0]
        return path if all(alert.get(k) for k in ("day", "node", "fired_at")) else read_any(path, out)

    def _verify(self, run: dict, out: Path) -> tuple[str, str, bool]:
        with self.db.read() as con:
            _, package = package_of(con, run["incident_id"])
        self._tell(run["id"], dict(stage="read", action="copying the day again, after the fix, read-only"))
        report = shown_all(verify(export(load_project(run["file"]), out, run["day"]), (package.court or {})["verification"]))
        for c in report["checks"]:
            self._tell(run["id"], dict(stage="verify", action=c["what"], result=c["result"], why=c["why"]))
        with self.db.write() as con:
            con.execute("INSERT INTO verifications VALUES (?, ?, ?, ?, ?)", [run["id"], run["incident_id"], report["status"], json.dumps(report), now()])
            if status := _AFTER.get(report["status"]):
                con.execute("UPDATE incidents SET status = ?, updated_at = ? WHERE id = ?", [status, now(), run["incident_id"]])
            desk.tell(con, run["incident_id"], f"Checked after the repair: {report['status'].replace('_', ' ').lower()}.")
            remember(con, run["incident_id"], package, f"Checked after the fix: {report['status'].replace('_', ' ').lower()}.")
        return "verified", {FIXED: "every planned check passed", NOT_FIXED: f"{len(report['failed'])} of {len(report['checks'])} planned checks failed"}.get(
            report["status"], "some planned checks could not be read from the new export"), False

    # small things ----------------------------------------------------------------------------------------------------------------------
    def _sorted(self, run_id: int, make: Callable[[], dict]) -> None:
        """What was found in the evidence, kept for the page that shows it. The investigation does not depend on it."""
        if found := breakdown.keep(self.settings.data, run_id, make):
            self._tell(run_id, dict(stage="sorted", action="sorted the evidence", files=len(found["files"]) + found["more_files"], parts=len(found["parts"]), moments=len(found["moments"]) + found["more_moments"],
                                    unread=sum(f["status"] not in ("processed", "irrelevant") for f in found["files"])))

    def _tell(self, run_id: int, step: dict) -> None:
        step = shown_all(step)
        with self.db.write() as con:
            con.execute("INSERT INTO events (run_id, at, stage, detail) VALUES (?, ?, ?, ?)",
                        [run_id, now(), step["stage"], json.dumps({k: v for k, v in step.items() if k != "stage"}, default=str)])

    @staticmethod
    def _plain(exc: Exception, run: dict) -> str:
        """The first line of the error, without the folder names of this computer and without secrets."""
        text = (str(exc).splitlines() or [""])[0] or type(exc).__name__
        file = Path(run["file"]).resolve()
        for root in {str(file.parent), file.parent.as_posix()}:
            text = text.replace(root, run["project"])
        if not is_live(run["file"]):
            text = text.replace(file.name, "these files")
        return SemanticRedactor().redact_text(text)[:400]

    def _watch(self) -> None:
        """Look for a new business day in every project. A day that keeps failing is tried a few times, not for ever."""
        while not self._stopping.wait(self.settings.watch_seconds):
            with self.db.read() as con:
                projects = con.execute("SELECT id, name, file FROM projects").fetchall()
            for p in projects:
                try:
                    day = last_day(load_project(p["file"]))
                    with self.db.read() as con:
                        done, failed = con.execute("SELECT COALESCE(SUM(state <> 'failed'), 0), COALESCE(SUM(state = 'failed'), 0) FROM runs WHERE project_id = ? AND day = ? AND kind = 'check'",
                                                   [p["id"], day]).fetchone()
                    if not done and failed < TRIES:
                        self.check(p["id"], day, None)
                except Refused:
                    continue
                except (ProjectError, ValueError, OSError, duckdb.Error) as exc:
                    log.warning("could not look for a new day", extra=dict(project=p["name"], why=self._plain(exc, dict(file=p["file"], project=p["name"]))))
