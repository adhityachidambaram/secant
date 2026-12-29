"""Many at once, a service that is killed, and requests nobody should send. bench/load.py measures the same with more servers; here a few have to come through without a scratch."""
from __future__ import annotations

import json
import random
import sqlite3
import threading
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

from bench import load
from service import runs
from service.app import create_app, new_user
from service.readings import Readings
from service.settings import Settings

PASSWORD = "a-long-test-password"


@pytest.fixture
def office(tmp_path):
    app = create_app(Settings(data=tmp_path / "data", hosts=["localhost"], level=2, signal_seconds=0))
    new_user(app.state.db, app.state.audit, "ada", "admin", PASSWORD, "test")
    with TestClient(app, base_url="http://localhost", raise_server_exceptions=False) as client:
        client.office = app
        client.headers["X-CSRF-Token"] = client.post("/api/session", json=dict(name="ada", password=PASSWORD)).json()["csrf"]
        yield client


@pytest.mark.slow
def test_a_busy_service_refuses_nobody_and_one_that_is_killed_keeps_what_it_said_was_safe():
    found = load.measure(servers=4, seconds=4, hours=1)
    assert found["refused_all"] == 0 and found["run"] == "incident" and found["sent"] >= 4, found
    assert found["still_there"] == found["said_safe"] == 4 and found["sound"], "both databases are whole, and so is the audit log"
    assert found["caught_up"] == found["sent_to_catch_up"] and found["catch_up_refused"] == 0


def test_what_was_measured_is_on_the_page():
    page, found = load.PAGE.read_text(encoding="utf-8"), json.loads(load.RESULT.read_text(encoding="utf-8"))
    assert load.put(page, load.tables(found)) == page, "run python -m bench.load --write"
    assert all(r["refused_all"] == 0 and r["still_there"] == r["said_safe"] and r["sound"] for r in found["rows"])


def test_the_audit_log_stays_whole_when_many_write_at_once(office):
    db, audit, wrong = office.office.state.db, office.office.state.audit, []

    def work(k: int) -> None:
        try:
            for i in range(15):
                with db.write() as con:
                    audit.add(con, f"worker-{k}", "wrote", str(i))
        except sqlite3.Error as exc:
            wrong.append(exc)
    threads = [threading.Thread(target=work, args=[k]) for k in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    page = office.get("/api/audit", params=dict(action="wrote")).json()
    assert not wrong and page["found"] == 120 and page["first_broken_line"] is None


def test_questions_about_readings_do_not_get_slower_with_the_days(tmp_path):
    class Counted(Readings):
        steps = 0

        @contextmanager
        def open(self):
            with super().open() as con:
                con.set_progress_handler(self._step, 100)
                yield con

        def _step(self) -> int:
            self.steps += 1
            return 0

    store, rnd = Counted(tmp_path / "readings.db"), random.Random(3)
    def grow(days: int) -> None:
        for asset in (1, 2, 5):
            for m in ("cpu", "mem", "a-new-one"):
                with store.open() as con:
                    con.execute("BEGIN")
                    con.executemany("INSERT OR REPLACE INTO raw VALUES (?, ?, ?, ?)", ((asset, m, 1e9 + 60 * i, rnd.random()) for i in range(1440 * days)))
                    con.execute("COMMIT")

    def cost(question) -> int:
        store.steps = 0
        question()
        return store.steps
    questions = [store.latest, lambda: store.last(2), lambda: store.since(2, 1e9 + 60 * 1000, 1e9 + 60 * 1100), lambda: store.add(2, [("cpu", 1e9 + 60 * 1400, 1.0)])]
    grow(1)
    first = [cost(q) for q in questions]
    grow(6)
    assert all(later <= before + 2 for before, later in zip(first, [cost(q) for q in questions], strict=True))
    with store.open() as con:
        newest = {(a, m): at for a, m, at in con.execute("SELECT asset, measure, MAX(at) FROM raw GROUP BY asset, measure")}
    assert {(a, m): at for a, ms in store.latest().items() for m, (at, _) in ms.items()} == newest and store.last(2) == max(at for (a, _), at in newest.items() if a == 2)
    assert store.last(3) is None and store.since(3, 0, 2e9) == {} and Readings(tmp_path / "empty.db").latest() == {}


def test_the_waiting_line_has_an_end(office, monkeypatch):
    monkeypatch.setattr(runs, "MOST_WAITING", 2)
    monkeypatch.setattr(office.office.state.runner._pool, "submit", lambda *_: None)  # nothing is taken off the line
    said = [office.post(f"/api/examples/{e['name']}") for e in office.get("/api/examples").json()[:3]]
    assert [s.status_code for s in said] == [202, 202, 429] and "try again" in said[2].json()["error"]


ODD = [None, [], {}, "text", 7, dict(name=None), dict(name="\u0000"), dict(name="x" * 5000), dict(uses=[-1, 2**70]), dict(readings=[dict(measure="cpu", at="now", value=float(10**308))]), dict(text=" " * 50), dict(owner={}), dict(upto=2**70), dict(other="../../x", kind="?")]


def test_no_odd_request_breaks_the_service(office):
    """Every route, with ids that don't exist or can't, and bodies that make no sense. It may refuse, never fall over, and never say what lies inside."""
    schema, tried = office.get("/api/openapi.json").json(), 0
    for path, methods in schema["paths"].items():
        for method in methods:
            if (method, path) in {("delete", "/api/session"), ("post", "/api/me/password")} or path.endswith("/events"):
                continue
            for given in ("0", "-1", str(2**70), "%00", "..%2f..%2fetc", "é'\"; --"):
                address = path
                while "{" in address:
                    address = address[:address.index("{")] + given + address[address.index("}") + 1:]
                for body in ODD if method != "get" else [None]:
                    answer = office.request(method, address, json=body)
                    tried += 1
                    assert answer.status_code < 500, (method, address, body, answer.text[:300])
                    assert "Traceback" not in answer.text and "sqlite" not in answer.text.lower()
                if "{" not in path:
                    break
    assert tried > 500 and office.get("/api/audit").json()["first_broken_line"] is None
