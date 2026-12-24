"""The demonstration: every answer is judged by what Secant names, the engineer's fix needs an approval, and none of it exists in the service."""
import time

import pytest
from fastapi.testclient import TestClient

from demo.web import FAULTS, create, judge
from demo.shop import CASES
from service.app import create_app
from service.settings import Settings


@pytest.fixture(scope="module")
def visitor(tmp_path_factory):
    with TestClient(create(tmp_path_factory.mktemp("demo")), base_url="http://localhost") as client:
        client.headers["X-CSRF-Token"] = client.post("/api/demo/session", json={}).json()["csrf"]
        yield client


def _broken(client, case: str) -> tuple[int, dict]:
    started = client.post(f"/api/demo/faults/{case}", json={}).json()
    for _ in range(600):
        run = client.get(f"/api/runs/{started['run_id']}").json()
        if run["state"] not in ("queued", "running"):
            return started["run_id"], run
        time.sleep(0.1)
    raise AssertionError("the run did not end")


def test_every_fault_of_the_company_has_a_button():
    assert set(FAULTS) == set(CASES)


def test_the_service_itself_has_none_of_the_demonstration(tmp_path):
    with TestClient(create_app(Settings(data=tmp_path, hosts=["localhost"])), base_url="http://localhost") as client:
        assert client.get("/api/demo").status_code == 404
        assert client.post("/api/demo/session", json={}).status_code in (404, 405)


def test_nothing_happens_without_a_session_and_its_token(visitor):
    stranger = TestClient(visitor.app, base_url="http://localhost")
    assert stranger.post("/api/demo/faults/discount", json={}).status_code == 401
    assert visitor.post("/api/demo/faults/discount", json={}, headers={"X-CSRF-Token": "wrong"}).status_code == 403
    assert visitor.post("/api/demo/faults/nothing", json={}).status_code == 404


def test_a_fault_is_found_then_approved_fixed_and_checked(visitor):
    number, run = _broken(visitor, "discount")
    assert visitor.get(f"/api/demo/runs/{number}").json()["right"]
    incident = run["incident_id"]
    assert visitor.post(f"/api/demo/fix/{incident}", json={}).status_code == 409

    ticket = visitor.post(f"/api/incidents/{incident}/review", json={}).json()["ticket"]
    shown = visitor.get(f"/api/incidents/{incident}").json()
    for piece in shown["must_open"]:
        visitor.get(f"/api/incidents/{incident}/evidence/{piece}", headers={"X-Review-Ticket": ticket})
    decision = dict(ticket=ticket, decision="approve", reason="The evidence fits.", plan_hash=shown["package"]["plan_hash"])
    assert visitor.post(f"/api/incidents/{incident}/decision", json=decision).status_code == 201

    assert visitor.post(f"/api/demo/fix/{incident}", json={}).status_code == 200
    checked = visitor.post(f"/api/incidents/{incident}/verify", json={}).json()
    for _ in range(600):
        if visitor.get(f"/api/runs/{checked['id']}").json()["state"] not in ("queued", "running"):
            break
        time.sleep(0.1)
    assert visitor.get(f"/api/incidents/{incident}").json()["status"] == "fixed"


def test_a_real_price_rise_raises_no_alarm(visitor):
    number, run = _broken(visitor, "peak")
    assert run["state"] == "quiet" and visitor.get(f"/api/demo/runs/{number}").json()["right"]


def test_an_answer_is_right_only_when_it_names_the_causes_and_nothing_else():
    truth, done = dict(expected=["change:a"]), dict(state="incident")
    said = lambda *causes, verdict="ROOT_CAUSE": judge(truth, done, dict(court=dict(verdict=verdict, causes=list(causes))))
    assert said("change:a")["right"]
    assert not said("change:b")["right"]
    assert not said("change:a", "job:x")["right"] and said("change:a", "job:x")["partly"]
    assert not said("change:a", verdict="INSUFFICIENT_EVIDENCE")["right"]
