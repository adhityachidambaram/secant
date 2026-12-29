"""One answer, asked again on copies of its evidence with one source left out. The incident and its evidence stay as they are."""
from __future__ import annotations

import json
import time
from hashlib import sha256
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from service import measured, without
from service.app import create_app, new_user
from service.settings import Settings

pytestmark = pytest.mark.slow
PASSWORD = "a-long-test-password"


@pytest.fixture
def client(tmp_path):
    app = create_app(Settings(data=tmp_path / "data", hosts=["localhost"], level=2, signal_seconds=0))
    for name, role in (("ida", "investigator"), ("vera", "viewer")):
        new_user(app.state.db, app.state.audit, name, role, PASSWORD, "test")
    with TestClient(app, base_url="http://localhost") as c:
        c.headers["X-CSRF-Token"] = c.post("/api/session", json=dict(name="ida", password=PASSWORD)).json()["csrf"]
        yield c


def _incident(client, name: str) -> dict:
    run = client.post(f"/api/examples/{name}").json()
    for _ in range(1200):
        run = client.get(f"/api/runs/{run['id']}").json()
        if run["state"] not in ("queued", "running"):
            break
        time.sleep(0.05)
    assert run["state"] == "incident", run
    return client.get(f"/api/incidents/{run['incident_id']}").json()


def _compared(client, incident: str) -> dict:
    for _ in range(1200):
        found = client.get(f"/api/incidents/{incident}/without").json()
        if found["state"] != "running":
            return found
        time.sleep(0.1)
    raise AssertionError("the comparison did not end")


def _prints(folder: Path) -> dict:
    return {f.name: sha256(f.read_bytes()).hexdigest() for f in folder.iterdir()}


def test_an_answer_is_asked_again_with_less_and_nothing_else_changes(client):
    example = without.Path(__file__).resolve().parent.parent / "bundles" / "full_03_sql_error"
    incident, before = _incident(client, example.name), _prints(example)
    at = f"/api/incidents/{incident['id']}/without"
    assert client.get(at).json() == dict(state="none", version=1, planned=0, rows=[], at=None, engine=None, repeated=None, engine_changed=None)
    begun = client.post(at)
    assert begun.status_code == 202 and begun.json()["state"] == "running" and client.post(at).status_code == 409, "once at a time"
    found = _compared(client, incident["id"])
    rows = {r["key"]: r for r in found["rows"]}
    assert found["state"] == "done" and len(rows) == found["planned"] and found["repeated"] is True and found["engine_changed"] is False
    assert (rows["all"]["root"], rows["all"]["outcome"]) == (incident["root"], "same")
    assert rows["ledger"]["root"] == incident["root"] and rows["ledger"]["outcome"] == rows["snapshot"]["outcome"] == "weaker", "without a ledger or a replay it is less sure"
    assert rows["jobs"]["outcome"] == "none" and rows["cause"]["outcome"] == "place", "with the culprit unrecorded it names where it broke, and blames no other change"
    assert "past" not in rows, "there were no earlier incidents to leave out"
    after = client.get(f"/api/incidents/{incident['id']}").json()
    assert (after["version"], after["status"], after["root"]) == (incident["version"], incident["status"], incident["root"]) and _prints(example) == before


def test_somebody_who_may_only_read_sees_the_comparison_and_cannot_start_it(client):
    incident = _incident(client, "full_03_sql_error")["id"]
    client.headers["X-CSRF-Token"] = client.post("/api/session", json=dict(name="vera", password=PASSWORD)).json()["csrf"]
    assert client.get(f"/api/incidents/{incident}/without").status_code == 200 and client.post(f"/api/incidents/{incident}/without").status_code == 403
    assert client.get("/api/incidents/none/without").status_code == 404


def test_a_broken_comparison_says_so_and_can_be_started_again(client, monkeypatch):
    incident = _incident(client, "full_03_sql_error")["id"]
    monkeypatch.setattr(without, "_ask", lambda *a: 1 / 0)
    client.post(f"/api/incidents/{incident}/without")
    assert _compared(client, incident)["state"] == "failed"
    monkeypatch.undo()
    monkeypatch.setattr(without, "_cases", lambda *a: [])
    assert client.post(f"/api/incidents/{incident}/without").status_code == 202 and _compared(client, incident)["state"] == "done"


@pytest.mark.parametrize("whole, less, outcome", [
    (("ROOT_CAUSE", "change:a", "HIGH"), ("ROOT_CAUSE", "change:a", "HIGH"), "same"),
    (("ROOT_CAUSE", "change:a", "HIGH"), ("ROOT_CAUSE", "change:a", "LOW"), "weaker"),
    (("ROOT_CAUSE", "change:a", "HIGH"), ("LIKELY_CAUSE", "change:a", "HIGH"), "weaker"),
    (("LIKELY_CAUSE", "change:a", "LOW"), ("ROOT_CAUSE", "change:a", "MEDIUM"), "stronger"),
    (("ROOT_CAUSE", "change:a", "HIGH"), ("INSUFFICIENT_EVIDENCE", "change:a", "LOW"), "none"),
    (("INSUFFICIENT_EVIDENCE", None, "LOW"), ("INSUFFICIENT_EVIDENCE", None, "LOW"), "same"),
    (("ROOT_CAUSE", "change:a", "HIGH"), ("LIKELY_CAUSE", "job:x", "MEDIUM"), "place"),
    (("ROOT_CAUSE", "change:a", "HIGH"), ("LIKELY_CAUSE", "change:b", "LOW"), "other"),
    (("ROOT_CAUSE", "change:a", "HIGH"), ("ROOT_CAUSE", "change:b", "MEDIUM"), "misled"),
    (("LIKELY_CAUSE", "service:x", "MEDIUM"), ("LIKELY_CAUSE", "service:y", "MEDIUM"), "misled"),
])
def test_what_became_of_the_answer(whole, less, outcome):
    assert without._outcome(*(dict(zip(("verdict", "root", "band"), a)) for a in (whole, less))) == outcome


def test_the_other_measurements_are_the_ones_in_the_files(client):
    more, results = client.get("/api/benchmarks/more").json(), without.Path(__file__).resolve().parent.parent / "docs" / "results"
    now = json.loads((results / "now.json").read_text(encoding="utf-8"))
    shown = next(v for v in more["versions"] if v["key"] == "now")
    assert {g["name"]: (g["n"], g["right"]) for g in shown["groups"]} == {k.replace("_", " "): (s["n"], s["right"]) for k, s in now["summary"].items()}
    assert len(more["detection"]) == len(json.loads((results / "detection.json").read_text(encoding="utf-8"))["rows"]) and more["speed"] and len(more["methods"]) == 7


def test_a_copy_without_result_files_shows_nothing_instead_of_something(monkeypatch, tmp_path):
    monkeypatch.setattr(measured, "RESULTS", tmp_path)
    assert measured.more() == dict(versions=[], detection=[], healthy_days=0, speed=[], methods=[], live=None)
