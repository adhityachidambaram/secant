"""What would Secant have said if less had been known? The same engine on copies of the same evidence, each time with one source left out.

It answers three questions about one answer: does it come out again when nothing is changed, which source does it stand on, and what happens when the
cause it named was never written down. An answer that gets less sure is a good one here. One that is just as sure of something else is not.

The evidence itself is only read. The results are kept beside it as a file; the incident, its package and its approval stay as they are."""
from __future__ import annotations

import json
import logging
import shutil
import sqlite3
import tempfile
import threading
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path

from agent.graph import run_secant
from schemas.approval_package import ApprovalPackage
from secant_court.court import run_info
from secant_court.files import read_json
from tools.evidence_folder import load_bundle

from .database import now
from .handed_in import is_live
from .review import Refused, package_of

log = logging.getLogger("secant.service")
SOURCES: dict[str, tuple[str, tuple[str, ...]]] = {
    "changes": ("The list of changes", ("changes.json",)),
    "logs": ("The logs", ("logs.jsonl",)),
    "runs": ("The runs of the jobs", ("runs.json",)),
    "metrics": ("The numbers of the tables", ("metrics.json",)),
    "ledger": ("The ledger, the second count", ("ledger.json",)),
    "snapshot": ("The copied rows, so nothing can be replayed", ("snapshot.duckdb",)),
    "sql": ("The queries", ("sql.json",)),
    "telemetry": ("The readings of the services", ("telemetry.csv",)),
    "jobs": ("The map of what needs what", ("jobs.json",)),
    "config": ("The configuration", ("config.json",)),
    "alerts": ("The other alerts", ("alerts.json",)),
    "past": ("Earlier incidents", ("past_incidents.json",)),
}
CAUSE, AT_ONCE = "cause", 2
_BANDS = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
_SURE = {"ROOT_CAUSE": 2, "FALSE_ALARM": 2, "LIKELY_CAUSE": 1}


class Without:
    """One comparison per version of an incident. It runs beside the investigations and never in their place."""

    def __init__(self, db, data: Path, level: int, submit: Callable) -> None:
        self.db, self.data, self.level, self._submit = db, data, level, submit
        self._lock, self._under_way = threading.Lock(), {}

    def read(self, incident: str, version: int | None) -> dict:
        with self.db.read() as con:
            row, _ = package_of(con, incident, version)
        with self._lock:
            running = self._under_way.get((incident, row["version"]))
            if running:
                return dict(running, rows=list(running["rows"]))
        kept = read_json(self._file(incident, row["version"]), {})[0]
        return kept or dict(state="none", version=row["version"], planned=0, rows=[])

    def start(self, incident: str, version: int | None) -> dict:
        with self.db.read() as con:
            row, package = package_of(con, incident, version)
            folder = self._folder(con, row)
        if not (package.court or {}).get("verdict"):
            raise Refused(409, "this answer was not made by experiments, so there is nothing to compare")
        cases = _cases(folder, package)
        with self._lock:
            if (incident, row["version"]) in self._under_way:
                raise Refused(409, "this comparison is already under way")
            if len(self._under_way) >= AT_ONCE:
                raise Refused(409, "two comparisons are already under way; wait for one of them to end")
            self._under_way[incident, row["version"]] = about = dict(state="running", version=row["version"], planned=len(cases) + 1, engine=run_info()["code_config_sha256"], at=now(), rows=[])
        self._submit(self._run, incident, row["version"], package, folder, cases, about)
        return self.read(incident, row["version"])

    def _run(self, incident: str, version: int, package: ApprovalPackage, folder: Path, cases: list[tuple[str, str]], about: dict) -> None:
        file = self._file(incident, version)
        try:
            again = _ask(folder, self.level)
            about["rows"] = [dict(key="all", what="Nothing left out", outcome="same" if again["plan_hash"] == package.plan_hash else _outcome(_of(package), again), **again)]
            about["repeated"] = again["plan_hash"] == package.plan_hash
            about["engine_changed"] = (package.court or {}).get("run", {}).get("code_config_sha256") not in (None, about["engine"])
            for key, what in cases:
                with tempfile.TemporaryDirectory(prefix="secant_without_", ignore_cleanup_errors=True) as place:
                    answer = _ask(_copy(folder, Path(place) / "evidence", key, package), self.level)
                about["rows"] = [*about["rows"], dict(key=key, what=what, outcome=_outcome(about["rows"][0], answer), **answer)]
            file.parent.mkdir(parents=True, exist_ok=True)
            part = file.with_suffix(".part")
            part.write_text(json.dumps(dict(about, state="done"), default=str), encoding="utf-8")
            part.replace(file)
        except Exception:
            log.exception("comparison stopped", extra=dict(incident=incident))
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(json.dumps(dict(about, state="failed"), default=str), encoding="utf-8")
        finally:
            with self._lock:
                self._under_way.pop((incident, version), None)

    def _file(self, incident: str, version: int) -> Path:
        return self.data / "without" / f"{sha256(incident.encode()).hexdigest()[:24]}-{version}.json"

    def _folder(self, con: sqlite3.Connection, row: sqlite3.Row) -> Path:
        """The evidence this version was made from: the copy of its run, or the files that were handed in when they already had the right shape."""
        given = con.execute("SELECT p.file FROM runs r JOIN projects p ON p.id = r.project_id WHERE r.id = ?", [row["run_id"]]).fetchone()["file"]
        for folder in (self.data / "evidence" / f"run-{row['run_id']}", *(() if is_live(given) else (Path(given),))):
            alert = read_json(folder / "alert.json", {})[0]
            if isinstance(alert, dict) and all(alert.get(k) for k in ("day", "node", "fired_at")):
                return folder
        raise Refused(409, "the evidence of this version is no longer here; investigate the day again")


def _cases(folder: Path, package: ApprovalPackage) -> list[tuple[str, str]]:
    """Only what is really there can be left out."""
    found = [(key, what) for key, (what, files) in SOURCES.items() if any(_holds_something(folder / f) for f in files)]
    return ([(CAUSE, "The named cause, as if nobody had written that change down")] if _named(folder, package) else []) + found


def _holds_something(file: Path) -> bool:
    return file.is_file() and (file.stat().st_size > 64 or file.read_text(encoding="utf-8", errors="replace").strip() not in ("", "{}", "[]", "null"))


def _named(folder: Path, package: ApprovalPackage) -> set[str]:
    causes = {c.removeprefix("change:") for c in (package.court or {}).get("causes") or [] if str(c).startswith("change:")}
    changes = read_json(folder / "changes.json", [])[0]
    return causes & {str(c.get("id")) for c in changes if isinstance(c, dict)}


def _copy(folder: Path, out: Path, key: str, package: ApprovalPackage) -> Path:
    """A copy of its own for every question, so nothing that happens to it can reach the original."""
    left_out = SOURCES[key][1] if key in SOURCES else ("changes.json",)
    out.mkdir()
    for file in folder.iterdir():
        if file.is_file() and file.name not in (*left_out, "alert.json"):
            shutil.copyfile(file, out / file.name)
    alert = read_json(folder / "alert.json", {})[0]
    if key == "ledger":  # the alert repeats what the ledger said
        alert = {k: v for k, v in alert.items() if k not in ("expected", "expected_from")}
    (out / "alert.json").write_text(json.dumps(alert), encoding="utf-8")
    if key == CAUSE:
        gone = _named(folder, package)
        (out / "changes.json").write_text(json.dumps([c for c in read_json(folder / "changes.json", [])[0] if not (isinstance(c, dict) and str(c.get("id")) in gone)]), encoding="utf-8")
    return out


def _ask(folder: Path, level: int) -> dict:
    return _of(run_secant(load_bundle(folder), level=level)[0])


def _of(package: ApprovalPackage) -> dict:
    court = package.court or {}
    return dict(verdict=court.get("verdict", "NOT_RUN"), root=court.get("root"), band=package.diagnosis.confidence_band.value, says=package.diagnosis.root_cause_summary, plan_hash=package.plan_hash)


def _outcome(whole: dict, less: dict) -> str:
    """same, weaker, stronger, none (no cause named), place (only where it broke, no longer which change broke it), other (a lead to something else),
    misled (something else, and sure enough to act on)"""
    sure, was = (_SURE.get(less["verdict"], 0), _BANDS[less["band"]]), (_SURE.get(whole["verdict"], 0), _BANDS[whole["band"]])
    if not sure[0]:
        return "same" if not was[0] else "none"
    if less["root"] == whole["root"]:
        return "same" if sure == was else "weaker" if sure[1] < was[1] or (sure[1] == was[1] and sure[0] < was[0]) else "stronger"
    if str(whole["root"]).startswith("change:") and not str(less["root"]).startswith("change:"):
        return "place"
    return "other" if less["band"] == "LOW" else "misled"
