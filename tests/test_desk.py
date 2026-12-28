"""Numbers, owners, comments and links of incidents. People add them, the answer stays as it was."""
from __future__ import annotations

import sqlite3
import time

import pytest
from fastapi.testclient import TestClient

from service.app import create_app, new_user
from service.database import MIGRATIONS, Database
from service.settings import Settings

pytestmark = pytest.mark.slow
PASSWORD = "a-long-test-password"


@pytest.fixture
def office(tmp_path):
    app = create_app(Settings(data=tmp_path / "data", hosts=["localhost"], level=2, signal_seconds=0))
    for name, role in (("ada", "admin"), ("ida", "investigator"), ("ira", "investigator"), ("anna", "approver"), ("vera", "viewer")):
        new_user(app.state.db, app.state.audit, name, role, PASSWORD, "test")

    def browser(name: str) -> TestClient:
        client = TestClient(app, base_url="http://localhost")
        client.headers["X-CSRF-Token"] = client.post("/api/session", json=dict(name=name, password=PASSWORD)).json()["csrf"]
        return client
    browser.app = app
    with TestClient(app, base_url="http://localhost"):
        yield browser


def _incident(client, name: str = "full_03_sql_error") -> str:
    run = client.post(f"/api/examples/{name}").json()
    for _ in range(1200):
        run = client.get(f"/api/runs/{run['id']}").json()
        if run["state"] not in ("queued", "running"):
            break
        time.sleep(0.05)
    assert run["state"] == "incident", run
    return run["incident_id"]


def test_incidents_are_numbered_in_order_and_keep_their_number(office):
    ida = office("ida")
    first, second = _incident(ida), _incident(ida, "full_06_config_change")
    lines = {i["id"]: i for i in ida.get("/api/incidents").json()}
    year = lines[first]["opened_at"][:4]
    assert (lines[first]["number"], lines[second]["number"]) == (f"INC-{year}-000001", f"INC-{year}-000002")
    assert _incident(ida) == first and ida.get(f"/api/incidents/{first}").json()["number"] == f"INC-{year}-000001", "looking again makes no new number"
    with office.app.state.db.write() as con, pytest.raises(sqlite3.IntegrityError):
        con.execute("UPDATE incident_numbers SET n = 7 WHERE incident_id = ?", [first])


def test_an_incident_is_handed_over_and_the_new_owner_hears_of_it(office):
    ida, ira = office("ida"), office("ira")
    incident = _incident(ida)
    at = f"/api/incidents/{incident}/owner"
    desk = ida.put(at, json=dict(owner="IRA")).json()
    assert desk["owner"] == "ira" and desk["people"] == ["ada", "anna", "ida", "ira"] and ida.get("/api/incidents").json()[0]["owner"] == "ira"
    notes = ira.get("/api/notifications").json()
    assert notes["unread"] == 1 and notes["notes"][0]["text"] == "ida gave you this incident." and ida.get("/api/notifications").json()["unread"] == 0
    assert ira.post("/api/notifications/read", json=dict(upto=notes["notes"][0]["id"])).json()["unread"] == 0
    ira.put(at, json=dict(owner="ira"))
    ira.put(at, json=dict(owner=None))
    assert [h["owner"] for h in ira.get(f"/api/incidents/{incident}/desk").json()["history"]] == ["ira", None], "the same owner again is no hand-over"
    assert ida.put(at, json=dict(owner="vera")).status_code == 409 and ida.put(at, json=dict(owner="nobody")).status_code == 404
    assert office("vera").put(at, json=dict(owner="ida")).status_code == 403


def test_comments_stay_as_written_without_the_secrets_in_them(office):
    ida, ira = office("ida"), office("ira")
    incident = _incident(ida)
    at = f"/api/incidents/{incident}/comments"
    before = ida.get(f"/api/incidents/{incident}").json()["package"]
    ida.post(at, json=dict(text="The rate table is odd. password=hunter2-is-secret"))
    desk = ira.post(at, json=dict(text="  <b>I'll look.</b> ")).json()
    assert [c["who"] for c in desk["comments"]] == ["ida", "ira"] and "hunter2" not in desk["comments"][0]["text"] and desk["comments"][1]["text"] == "<b>I'll look.</b>"
    assert ida.get("/api/notifications").json()["notes"][0]["text"] == "ira wrote a comment." and ida.get("/api/incidents").json()[0]["comments"] == 2
    assert ida.get(f"/api/incidents/{incident}").json()["package"] == before, "a comment is no evidence"
    assert ida.post(at, json=dict(text="   ")).status_code == 422 and ida.post(at, json=dict(text="x" * 4001)).status_code == 422
    for change in ("UPDATE comments SET text = 'other'", "DELETE FROM comments"):
        with pytest.raises(sqlite3.IntegrityError), office.app.state.db.write() as con:
            con.execute(change)


def test_incidents_are_linked_by_number_once_and_seen_from_both_sides(office):
    ida = office("ida")
    first, second = _incident(ida), _incident(ida, "full_06_config_change")
    number = {i["id"]: i["number"] for i in ida.get("/api/incidents").json()}
    desk = ida.post(f"/api/incidents/{first}/links", json=dict(other=number[second].lower(), kind="came from")).json()
    assert [(x["incident_id"], x["kind"], x["back"]) for x in desk["links"]] == [(second, "came from", False)]
    other = ida.get(f"/api/incidents/{second}/desk").json()
    assert [(x["incident_id"], x["back"]) for x in other["links"]] == [(first, True)]
    assert ida.post(f"/api/incidents/{second}/links", json=dict(other=first, kind="related")).status_code == 409, "one link for two incidents"
    assert ida.post(f"/api/incidents/{first}/links", json=dict(other=first, kind="related")).status_code == 409 and ida.post(f"/api/incidents/{first}/links", json=dict(other="INC-1999-000001", kind="related")).status_code == 404
    assert ida.delete(f"/api/incidents/{second}/links/{other['links'][0]['id']}").json()["links"] == [] and ida.delete(f"/api/incidents/{second}/links/{other['links'][0]['id']}").status_code == 404
    assert ida.post(f"/api/incidents/{second}/links", json=dict(other=first, kind="related")).status_code == 201


def test_the_owner_hears_of_a_decision_and_nobody_of_their_own(office):
    ida, anna = office("ida"), office("anna")
    incident = _incident(ida)
    ida.put(f"/api/incidents/{incident}/owner", json=dict(owner="ida"))
    review = anna.post(f"/api/incidents/{incident}/review").json()
    answer = anna.post(f"/api/incidents/{incident}/decision", json=dict(ticket=review["ticket"], decision="send_back", reason="Check the other table as well.", plan_hash=review["plan_hash"]))
    assert answer.status_code == 201, answer.text
    assert [n["text"] for n in ida.get("/api/notifications").json()["notes"]] == ["anna decided: sent back."] and anna.get("/api/notifications").json()["notes"] == []


def test_every_step_is_in_the_audit_log(office):
    ida = office("ida")
    incident = _incident(ida)
    ida.put(f"/api/incidents/{incident}/owner", json=dict(owner="ida"))
    ida.post(f"/api/incidents/{incident}/comments", json=dict(text="Seen."))
    log = office("ada").get("/api/audit").json()
    assert {"owner set", "comment written"} <= {line["action"] for line in log["lines"]} and log["first_broken_line"] is None
    assert not any("Seen." in str(line) for line in log["lines"]), "that somebody wrote is logged, not what"


def test_incidents_from_before_get_their_numbers_in_the_order_they_were_opened(tmp_path):
    file = tmp_path / "secant.db"
    con = sqlite3.connect(file, isolation_level=None)
    for step, name in enumerate(("001_start.sql", "002_signals.sql"), 1):
        con.executescript((MIGRATIONS / name).read_text(encoding="utf-8") + f"\nPRAGMA user_version = {step};")
    con.execute("INSERT INTO projects (id, name, file, added_at) VALUES (1, 'shop', 'x', '2025-12-01')")
    for i, opened in (("late", "2026-01-03"), ("old", "2025-12-30"), ("early", "2026-01-02")):
        con.execute("INSERT INTO incidents VALUES (?, 1, ?, 'waiting', 1, 'h', 'HIGH', 'LOW', 'ROOT_CAUSE', NULL, ?, ?)", [i, opened, opened, opened])
    con.close()
    with Database(file).read() as con:
        assert [tuple(r) for r in con.execute("SELECT incident_id, year, n FROM incident_numbers ORDER BY year, n")] == [("old", 2025, 1), ("early", 2026, 1), ("late", 2026, 2)]
    assert (tmp_path / "secant-before-003.db").is_file()
