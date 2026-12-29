"""The demonstration in a browser: a sample company you can break, with Secant watching it.

  python -m demo.web [--port 8470]

Breaking the company and applying a fix are the platform's side and the engineer's; both exist only here. Secant itself only reads, as
everywhere. The demonstration answers on this computer only and signs the visitor in without a password."""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import secrets
import shutil
import sys
import threading
import webbrowser
from datetime import datetime
from pathlib import Path

import duckdb
import uvicorn
from fastapi import FastAPI, Response

from demo.servers import SampleServers
from demo.shop import CASES, EDITS, Shop
from service.app import create_app, new_project, new_user
from service.database import now
from service.review import Refused
from service.security import MAY, Person, sign_in
from service.settings import Settings

# what a button says, in the order shown; CASES in demo/shop.py says what happens
FAULTS = dict(
    discount=("Someone changes the code", "Discounts go missing"),
    cancelled=("Someone changes the code", "Cancelled parcels get billed"),
    fuel=("Someone changes the code", "Fuel surcharge read wrong"),
    crash=("Someone changes the code", "A step crashes"),
    renamed=("Someone changes the code", "A column is renamed"),
    duplicates=("The data arrives bad", "The carrier sends rows twice"),
    cents=("The data arrives bad", "Air prices arrive in cents"),
    two=("Harder to see", "Two faults on one night"),
    peak_and_discount=("Harder to see", "A price rise hides a bug"),
    peak=("Harder to see", "A real price rise: no fault"),
)
VISITOR = "visitor"


class Companies:
    """The sample company is made once; every fault a visitor asks for happens to a fresh copy of it."""

    def __init__(self, home: Path, seed: int) -> None:
        self.home, self.template = home, home / "parcel-shop"
        Shop(self.template).create(seed)
        self._number = itertools.count(1)

    def history(self) -> list[dict]:
        """The report and the ledger for every quiet night so far."""
        shop = Shop(self.template)
        with duckdb.connect(str(shop.folder / "warehouse.duckdb"), read_only=True) as con:
            report = dict(con.execute("SELECT CAST(ship_day AS VARCHAR), revenue FROM daily_revenue").fetchall())
        ledger = dict(csv.reader((shop.state / "ledger.csv").read_text(encoding="utf-8").splitlines()[1:]))
        return [dict(day=d, report=float(report[d]) if d in report else None, ledger=float(ledger[d])) for d in sorted(ledger)]

    def break_one(self, case: str) -> tuple[Path, dict]:
        """A copy of the company, spoiled and run for one night, and what a right answer about it has to name."""
        name = f"parcel-shop-{next(self._number)}"
        folder = self.home / name
        shutil.copytree(self.template, folder)
        project = folder / "secant.yaml"
        project.write_text(project.read_text(encoding="utf-8").replace("name: parcel-shop", f"name: {name}", 1), encoding="utf-8", newline="\n")
        shop = Shop(folder)
        shop.spoil(case)
        day = shop.night()
        wrong = {summary for key, (summary, *_) in EDITS.items() if key != "peak"}
        made = shop.git("log", "--format=%h%x09%s", "--abbrev=10", f"--since={day}T00:00:00+05:30").splitlines()
        expected = [f"change:{commit}" for commit, summary in (line.split("\t", 1) for line in made) if summary in wrong]
        expected += ["job:load_shipments"] if case in ("duplicates", "cents", "two") else []
        return folder, dict(case=case, title=FAULTS[case][1], what=CASES[case], expected=sorted(expected))


def judge(truth: dict, run: dict, package: dict | None) -> dict:
    """What was broken beside what Secant said. An answer counts only when it names the causes, all of them and nothing else."""
    court = (package or {}).get("court") or {}
    said = sorted(court.get("causes") or [court.get("root")]) if court.get("verdict") in ("ROOT_CAUSE", "LIKELY_CAUSE") else []
    done = run["state"] in ("quiet", "incident")
    return dict(truth, said=said, done=done, right=done and said == truth["expected"], partly=done and said != truth["expected"] and bool(set(said) & set(truth["expected"])))


def routes(companies: Companies, password: str, app: FastAPI) -> None:
    allowed, db, audit = app.state.allowed, app.state.db, app.state.audit
    truths: dict[int, dict] = {}
    history = companies.history()
    one_at_a_time = threading.Lock()

    @app.get("/api/demo")
    def about() -> dict:
        return dict(company="Parcel shop", history=history, faults=[dict(id=key, group=group, title=title, what=CASES[key]) for key, (group, title) in FAULTS.items()], servers=app.state.sample.about())

    @app.post("/api/demo/servers/{fault}")
    def break_server(fault: str, _=allowed("check")) -> dict:
        return app.state.sample.break_it(fault)

    @app.post("/api/demo/session")
    def enter(response: Response) -> dict:
        with db.write() as con:
            who, token = sign_in(con, VISITOR, password, "local", 12)
            audit.add(con, who.name, "signed in", who.name)
        response.set_cookie("secant", token, max_age=12 * 3600, httponly=True, samesite="strict", path="/")
        return dict(name=who.name, role=who.role, may=sorted(MAY[who.role]), csrf=who.csrf)

    @app.post("/api/demo/faults/{case}", status_code=202)
    def break_company(case: str, who=allowed("check")) -> dict:
        if case not in FAULTS:
            raise Refused(404, "no such fault")
        with one_at_a_time:
            folder, truth = companies.break_one(case)
        project = new_project(db, audit, str(folder), who.name)
        run_id = app.state.runner.check(project["id"], None, who)
        truths[run_id] = truth
        return dict(run_id=run_id, title=truth["title"], what=truth["what"])

    @app.get("/api/demo/runs/{run_id}")
    def reveal(run_id: int, _=allowed("read")) -> dict:
        if run_id not in truths:
            raise Refused(404, "this run was not started from the demonstration")
        with db.read() as con:
            run = con.execute("SELECT * FROM runs WHERE id = ?", [run_id]).fetchone()
            package = con.execute("SELECT package FROM packages WHERE run_id = ?", [run_id]).fetchone()
        return judge(truths[run_id], dict(run), json.loads(package[0]) if package else None)

    @app.post("/api/demo/fix/{incident_id}")
    def fix(incident_id: str, who=allowed("check")) -> dict:
        with db.read() as con:
            row = con.execute("SELECT i.status, p.file FROM incidents i JOIN projects p ON p.id = i.project_id WHERE i.id = ?", [incident_id]).fetchone()
        folder = Path(row["file"]).parent if row else None
        if folder is None or not folder.is_relative_to(companies.home):
            raise Refused(404, "only the sample company can be fixed from here")
        if row["status"] not in ("approved", "not_fixed"):
            raise Refused(409, "approve the plan first: an engineer carries out only what somebody approved")
        with one_at_a_time:
            try:
                day = Shop(folder).fix()
            except (SystemExit, OSError, duckdb.Error) as exc:
                raise Refused(409, f"the sample company could not be fixed: {str(exc).splitlines()[0][:200]}") from exc
        with db.write() as con:
            audit.add(con, "engineer", "fixed outside Secant", incident_id, at=now())
        return dict(done=f"The engineer took the change back, or loaded a clean file, and ran {day} again.")


def create(home: Path, seed: int = 7) -> FastAPI:
    """The service with the demonstration's routes, on a fresh sample company under `home`."""
    home = home.resolve()
    companies, password = Companies(home, seed), secrets.token_urlsafe(24)
    app = create_app(Settings(data=home / "service", level=2), extra=lambda app: routes(companies, password, app))
    new_user(app.state.db, app.state.audit, VISITOR, "approver", password, "demo")
    with app.state.db.read() as con:
        who = Person(*con.execute("SELECT id, name, role FROM users WHERE name = ?", [VISITOR]).fetchone())
    app.state.sample = SampleServers(app, who, seed)
    return app


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m demo.web", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8470)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args(argv)
    home, address = Path("outputs") / f"demo-{datetime.now():%Y%m%d-%H%M%S}", f"http://localhost:{a.port}"
    print("Making the sample company (about ten seconds) ...", flush=True)
    app = create(home, a.seed)
    print(f"\n  open {address}\n  no sign-in needed; stop with Ctrl+C\n", flush=True)
    if not a.no_browser:
        threading.Timer(1.5, webbrowser.open, [address]).start()
    app.state.sample.start()
    uvicorn.run(app, host="127.0.0.1", port=a.port, log_level="warning", server_header=False, timeout_graceful_shutdown=3)
    return 0


if __name__ == "__main__":
    sys.exit(main())
