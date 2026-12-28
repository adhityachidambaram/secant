"""The service: accounts, the approval workflow, the runner and the database, tested through the HTTP API on a real small company."""
from __future__ import annotations

import json
import shutil
import sqlite3
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.slow
from fastapi.testclient import TestClient

from demo.shop import Shop
from service import app as app_module
from service import runs, security
from service.app import create_app, new_project, new_user
from service.database import Database
from service.security import AuditLog
from service.settings import Settings

PASSWORD = "correct horse battery"
ROLES = ("viewer", "investigator", "approver", "admin")


@pytest.fixture(scope="module")
def broken_shop(tmp_path_factory) -> Path:
    """A lost discount and a file delivered twice on the same day; the nightly run has already happened."""
    shop = Shop(tmp_path_factory.mktemp("company") / "shop")
    shop.create(7)
    shop.spoil("two")
    shop.night()
    with (shop.folder / "state" / "pipeline.log").open("a", encoding="utf-8") as log:
        log.write("2026-12-22T01:30:00 ERROR load_shipments: retry after login failed, password=Zx81-kLm9-QqTz token ghp_abcdefghijklmnopqrstuvwxyz0123456789\n")
    return shop.folder


class Office:
    """The running service, and one browser per person."""

    def __init__(self, data: Path, **settings) -> None:
        self.settings = Settings(data=data, hosts=["localhost"], level=2, **settings)
        self.app = create_app(self.settings)
        self.db, self.audit, self.runner = self.app.state.db, self.app.state.audit, self.app.state.runner
        for role in ROLES:
            new_user(self.db, self.audit, role, role, PASSWORD, "console")

    def browser(self, name: str | None = None, password: str = PASSWORD) -> TestClient:
        client = TestClient(self.app, base_url="http://localhost")
        if name:
            answer = client.post("/api/session", json=dict(name=name, password=password))
            assert answer.status_code == 200, answer.text
            client.headers["X-CSRF-Token"] = answer.json()["csrf"]
        return client

    def project(self, folder: Path) -> int:
        return new_project(self.db, self.audit, str(folder), "admin")["id"]

    def ended(self, run_id: int, seconds: float = 90) -> dict:
        client, until = self.browser("viewer"), time.monotonic() + seconds
        while time.monotonic() < until:
            run = client.get(f"/api/runs/{run_id}").json()
            if run["state"] not in ("queued", "running"):
                return run
            time.sleep(0.05)
        raise AssertionError("the run did not end")

    def approved(self, person: TestClient, incident: str) -> dict:
        ticket = person.post(f"/api/incidents/{incident}/review").json()
        for e in ticket["must_open"]:
            assert person.get(f"/api/incidents/{incident}/evidence/{e}", headers={"X-Review-Ticket": ticket["ticket"]}).status_code == 200
        return _decide(person, incident, ticket, "approve")


def _decide(person: TestClient, incident: str, ticket: dict, decision: str, **changes):
    body = dict(ticket=ticket["ticket"], decision=decision, reason="read and agreed", plan_hash=ticket["plan_hash"]) | changes
    return person.post(f"/api/incidents/{incident}/decision", json=body)


@pytest.fixture(autouse=True)
def cheap_passwords(monkeypatch):
    monkeypatch.setattr(security, "COST", (2, 8, 1))


@pytest.fixture
def office(tmp_path):
    made = Office(tmp_path / "data")
    with TestClient(made.app, base_url="http://localhost"):
        yield made


@pytest.fixture(scope="module")
def investigated(broken_shop, tmp_path_factory) -> tuple[Path, str]:
    """A data folder with one finished investigation, copied for each test that changes it."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(security, "COST", (2, 8, 1))
        made = Office(tmp_path_factory.mktemp("done") / "data")
        with TestClient(made.app, base_url="http://localhost"):
            run = made.ended(made.runner.check(made.project(broken_shop), None, None))
    assert run["state"] == "incident", run
    return made.settings.data, run["incident_id"]


@pytest.fixture
def waiting(investigated, tmp_path):
    """The service with one incident that waits for a decision."""
    data, incident = investigated
    shutil.copytree(data, tmp_path / "data")
    made = Office.__new__(Office)
    made.settings = Settings(data=tmp_path / "data", hosts=["localhost"], level=2)
    made.app = create_app(made.settings)
    made.db, made.audit, made.runner = made.app.state.db, made.app.state.audit, made.app.state.runner
    with TestClient(made.app, base_url="http://localhost"):
        yield made, incident


# the whole way ------------------------------------------------------------------------------------------------------------------------------
def test_from_a_broken_night_to_a_checked_fix(broken_shop, office, tmp_path):
    folder = tmp_path / "shop"
    shutil.copytree(broken_shop, folder)
    admin, investigator, approver = (office.browser(r) for r in ("admin", "investigator", "approver"))
    project = admin.post("/api/projects", json=dict(file=str(folder))).json()
    run = investigator.post(f"/api/projects/{project['id']}/check", json={}).json()
    events = [line for line in investigator.get(f"/api/runs/{run['id']}/events").text.splitlines() if line.startswith("data:")]
    stages = [json.loads(e[5:]).get("stage") for e in events]
    assert {"read", "scan", "observe", "tested", "replayed", "suspect", "verdict", "gate"} <= set(stages)
    ended = office.ended(run["id"])
    incident = investigator.get(f"/api/incidents/{ended['incident_id']}").json()
    court = incident["package"]["court"]
    assert incident["status"] == "waiting" and incident["package"]["gate_status"] == "pending_human_approval" and court["band"] == "HIGH"
    assert court["root"].startswith("change:") and "load_shipments" in incident["headline"]
    assert all(e["detail"] is None for e in court["evidence"]) and set(incident["must_open"]) <= {e["id"] for e in court["evidence"]}
    assert investigator.post(f"/api/incidents/{incident['id']}/verify").status_code == 409  # nothing approved yet

    decided = office.approved(approver, incident["id"])
    assert decided.status_code == 201 and decided.json()["reviewer"] == "approver"
    assert investigator.get(f"/api/incidents/{incident['id']}").json()["status"] == "approved"

    too_early = office.ended(investigator.post(f"/api/incidents/{incident['id']}/verify").json()["id"])
    assert too_early["state"] == "verified" and "failed" in too_early["message"]
    assert investigator.get(f"/api/incidents/{incident['id']}").json()["status"] == "not_fixed"

    Shop(folder).fix()  # the engineer, outside Secant
    office.ended(investigator.post(f"/api/incidents/{incident['id']}/verify").json()["id"])
    after = investigator.get(f"/api/incidents/{incident['id']}").json()
    assert after["status"] == "fixed" and [c["status"] for c in after["checks_after"]] == ["NOT_FIXED", "FIXED"]
    found = investigator.get("/api/knowledge", params=dict(q="discount staging shipments")).json()
    assert found[0]["link"] == incident["id"] and found[0]["kind"] == "incident"
    page = admin.get("/api/audit").json()
    done = [line["action"] for line in reversed(page["lines"])]
    assert page["first_broken_line"] is None and done.index("evidence opened") < done.index("decided: approve") < done.index("verify ended")
    assert not (office.settings.data / "evidence" / f"run-{too_early['id']}").exists()


def test_checking_again_changes_nothing_when_the_answer_is_the_same(waiting):
    office, incident = waiting
    again = office.ended(office.runner.check(1, None, None))
    assert again["state"] == "incident" and "same answer as version 1" in again["message"]
    shown = office.browser("viewer").get(f"/api/incidents/{incident}").json()
    assert shown["versions"] == [1] and shown["status"] == "waiting"
    assert not (office.settings.data / "evidence" / f"run-{again['id']}").exists()


def test_a_plan_that_was_sent_back_gets_a_new_round(waiting):
    office, incident = waiting
    approver = office.browser("approver")
    ticket = approver.post(f"/api/incidents/{incident}/review").json()
    assert _decide(approver, incident, ticket, "send_back", reason="add the refunds ledger").status_code == 201
    office.ended(office.runner.check(1, None, None))
    shown = approver.get(f"/api/incidents/{incident}").json()
    assert shown["status"] == "waiting" and shown["versions"] == [1, 2] and shown["decisions"][0]["reason"] == "add the refunds ledger"
    assert approver.get(f"/api/incidents/{incident}", params=dict(version=1)).json()["shown_version"] == 1


# approval -----------------------------------------------------------------------------------------------------------------------------------
def test_nobody_approves_what_they_have_not_opened(waiting):
    office, incident = waiting
    approver = office.browser("approver")
    ticket = approver.post(f"/api/incidents/{incident}/review").json()
    assert ticket["must_open"] and ticket["obstacle"] is None
    refused = _decide(approver, incident, ticket, "approve")
    assert refused.status_code == 409 and all(e in refused.json()["error"] for e in ticket["must_open"])
    for e in ticket["must_open"]:
        assert approver.get(f"/api/incidents/{incident}/evidence/{e}").status_code == 200  # read, but not as part of the review
    assert _decide(approver, incident, ticket, "approve").status_code == 409


def test_a_ticket_works_once_for_one_person_and_one_plan(waiting):
    office, incident = waiting
    new_user(office.db, office.audit, "second approver", "approver", PASSWORD, "console")
    first, second = office.browser("approver"), office.browser("second approver")
    ticket = first.post(f"/api/incidents/{incident}/review").json()
    assert _decide(second, incident, ticket, "reject").status_code == 409
    assert _decide(first, incident, ticket, "reject", plan_hash="0" * 64).status_code == 409
    assert _decide(first, incident, ticket, "reject", reason="   ").status_code == 422
    assert _decide(first, incident, ticket, "reject").status_code == 201
    assert _decide(first, incident, ticket, "approve").status_code == 409
    assert second.post(f"/api/incidents/{incident}/review").status_code == 409


def test_an_old_ticket_and_an_old_version_cannot_be_decided(waiting):
    office, incident = waiting
    approver = office.browser("approver")
    ticket = approver.post(f"/api/incidents/{incident}/review").json()
    with office.db.write() as con:
        con.execute("UPDATE reviews SET expires_at = '2000-01-01T00:00:00+00:00'")
    assert _decide(approver, incident, ticket, "reject").status_code == 409
    ticket = approver.post(f"/api/incidents/{incident}/review").json()
    with office.db.write() as con:
        con.execute("INSERT INTO packages SELECT incident_id, 2, run_id, plan_hash, package, evidence, trace, picture, created_at FROM packages")
        con.execute("UPDATE incidents SET version = 2")
    assert "changed while you were reading" in _decide(approver, incident, ticket, "reject").json()["error"]


@pytest.mark.parametrize("column, change", [("package", lambda p: p | dict(scope_level=1)), ("evidence", lambda e: {k: v | dict(raw_snippet="edited") for k, v in e.items()})])
def test_a_package_or_evidence_edited_in_the_database_cannot_be_approved(waiting, column, change):
    office, incident = waiting
    approver = office.browser("approver")
    ticket = approver.post(f"/api/incidents/{incident}/review").json()
    for e in ticket["must_open"]:
        approver.get(f"/api/incidents/{incident}/evidence/{e}", headers={"X-Review-Ticket": ticket["ticket"]})
    with office.db.write() as con:
        con.execute("DROP TRIGGER packages_stay")
        text = con.execute(f"SELECT {column} FROM packages").fetchone()[0]
        con.execute(f"UPDATE packages SET {column} = ?", [json.dumps(change(json.loads(text)))])
    assert _decide(approver, incident, ticket, "approve").status_code == 409
    assert approver.get(f"/api/incidents/{incident}").json()["status"] == "waiting"


def test_an_unsettled_answer_cannot_be_approved(waiting):
    office, incident = waiting
    package = json.loads(office.db._connect().execute("SELECT package FROM packages").fetchone()[0])
    package["diagnosis"]["confidence_band"] = "LOW"
    with office.db.write() as con:
        con.execute("DROP TRIGGER packages_stay")
        con.execute("UPDATE packages SET package = ?", [json.dumps(package)])
    approver = office.browser("approver")
    ticket = approver.post(f"/api/incidents/{incident}/review").json()
    assert "does not settle a cause" in ticket["obstacle"]
    assert _decide(approver, incident, ticket, "approve").status_code == 409


def test_runs_are_listed_newest_first_and_by_state(waiting):
    office, incident = waiting
    viewer = office.browser("viewer")
    first = viewer.get("/api/runs").json()
    assert [(r["state"], r["incident_id"]) for r in first] == [("incident", incident)]
    again = office.ended(office.browser("investigator").post(f"/api/projects/{viewer.get('/api/projects').json()[0]['id']}/check", json={}).json()["id"])
    both = viewer.get("/api/runs").json()
    assert [r["id"] for r in both] == [again["id"], first[0]["id"]] and viewer.get(f"/api/runs/{again['id']}").json() == both[0]
    assert viewer.get("/api/runs", params=dict(limit=1)).json() == both[:1] and viewer.get("/api/runs", params=dict(state="failed")).json() == []
    assert viewer.get("/api/runs", params=dict(state="lost")).status_code == 422


def test_the_measured_results_come_from_the_results_folder(office, monkeypatch, tmp_path):
    viewer = office.browser("viewer")
    assert viewer.get("/api/benchmarks").json() == json.loads(app_module.MEASURED.read_text(encoding="utf-8"))
    monkeypatch.setattr(app_module, "MEASURED", tmp_path / "summary.json")
    assert viewer.get("/api/benchmarks").status_code == 404


# people -------------------------------------------------------------------------------------------------------------------------------------
_BODIES = {"/api/session/password": dict(old=PASSWORD, new=PASSWORD), "/api/users": dict(name="somebody new", role="viewer", password=PASSWORD), "/api/users/{user_id}": {},
           "/api/projects": dict(file="nowhere"), "/api/projects/{project_id}/check": {}, "/api/intake/{intake_id}/start": {}, "/api/assets": dict(name="none"), "/api/incidents/{incident_id}/owner": dict(owner=None), "/api/incidents/{incident_id}/comments": dict(text="x"),
           "/api/incidents/{incident_id}/links": dict(other="none", kind="related"), "/api/notifications/read": dict(upto=0), "/api/assets/{asset_id}/uses": dict(uses=[]), "/api/incidents/{incident_id}/decision": dict(ticket="t" * 32, decision="reject", reason="x", plan_hash="0" * 64)}
_NEEDS = {("GET", "/api/users"): "manage", ("POST", "/api/users"): "manage", ("PATCH", "/api/users/{user_id}"): "manage", ("POST", "/api/projects"): "manage", ("GET", "/api/audit"): "manage",
          ("POST", "/api/assets"): "manage", ("POST", "/api/assets/{asset_id}/key"): "manage", ("PUT", "/api/assets/{asset_id}/uses"): "manage", ("DELETE", "/api/assets/{asset_id}"): "manage",
          ("POST", "/api/signals/{signal_id}/investigate"): "check",
          ("POST", "/api/projects/{project_id}/check"): "check", ("POST", "/api/incidents/{incident_id}/verify"): "check", ("POST", "/api/incidents/{incident_id}/without"): "check",
          ("PUT", "/api/incidents/{incident_id}/owner"): "check", ("POST", "/api/incidents/{incident_id}/comments"): "check", ("POST", "/api/incidents/{incident_id}/links"): "check",
          ("DELETE", "/api/incidents/{incident_id}/links/{link_id}"): "check",
          ("POST", "/api/examples/{name}"): "check", ("POST", "/api/uploads"): "check",
          ("POST", "/api/intake"): "check", ("PUT", "/api/intake/{intake_id}/files"): "check", ("DELETE", "/api/intake/{intake_id}/files"): "check", ("POST", "/api/intake/{intake_id}/start"): "check",
          ("POST", "/api/incidents/{incident_id}/review"): "decide", ("POST", "/api/incidents/{incident_id}/decision"): "decide"}
_OPEN = {("POST", "/api/session"), ("GET", "/api/health")}
_COLLECTOR = ("POST", "/api/collect")  # asks for the key of a server, never for a person


def _requests(office):
    for path, methods in office.app.openapi()["paths"].items():
        for method in (m.upper() for m in methods):
            url = path.format(user_id=99, project_id=99, run_id=99, incident_id="none", evidence_id="E1", form="json", name="none", intake_id="none", asset_id=99, signal_id=99, link_id=99)
            yield method, path, url + ("?q=discount" if path == "/api/knowledge" else "")


def test_every_route_asks_who_is_there_and_what_they_may_do(office):
    """Built from the routes themselves, so a new route without a rule fails here."""
    nobody, people = office.browser(), {role: office.browser(role) for role in ROLES}
    for method, path, url in _requests(office):
        if (method, path) in _OPEN or (method, path) == ("DELETE", "/api/session"):
            continue
        if (method, path) == _COLLECTOR:
            assert {b.request(method, url, json=dict(readings=[])).status_code for b in (nobody, *people.values())} == {401}
            continue
        assert nobody.request(method, url, json=_BODIES.get(path)).status_code == 401, (method, path)
        need = _NEEDS.get((method, path), "read")
        for role, browser in people.items():
            got = browser.request(method, url, json=_BODIES.get(path)).status_code
            assert (got != 403) == (need in security.MAY[role]), (method, path, role, got)


def test_whoever_hands_out_rights_cannot_approve():
    assert not any({"manage", "decide"} <= rights for rights in security.MAY.values())


def test_a_change_needs_the_page_it_comes_from(office):
    browser = office.browser("admin")
    body = dict(name="somebody", role="viewer", password=PASSWORD)
    assert browser.post("/api/users", json=body, headers={"X-CSRF-Token": "wrong"}).status_code == 403
    assert browser.post("/api/users", json=body, headers={"Origin": "http://evil.example"}).status_code == 403
    assert browser.post("/api/users", json=body, headers={"Origin": "http://localhost"}).status_code == 201
    assert browser.get("/api/session", headers={"Host": "evil.example"}).status_code == 400


def test_guessing_passwords_is_stopped(office):
    guess = office.browser()
    answers = [guess.post("/api/session", json=dict(name="approver", password="wrong guess")) for _ in range(6)]
    assert [a.status_code for a in answers] == [401] * 5 + [429]
    assert guess.post("/api/session", json=dict(name="approver", password=PASSWORD)).status_code == 429
    assert guess.post("/api/session", json=dict(name="viewer", password=PASSWORD)).status_code == 200
    many = [guess.post("/api/session", json=dict(name=f"name {i}", password="wrong guess")).status_code for i in range(20)]
    assert many[0] == 401 and many[-1] == 429


def test_an_unknown_name_and_a_wrong_password_look_the_same(office):
    a, b = (office.browser().post("/api/session", json=dict(name=n, password="wrong guess")).json()["error"] for n in ("viewer", "nobody here"))
    assert a == b


def test_sessions_end_when_they_should(office):
    admin, viewer = office.browser("admin"), office.browser("viewer")
    other = office.browser("viewer")
    assert viewer.post("/api/session/password", json=dict(old=PASSWORD, new="another long password")).status_code == 204
    assert viewer.get("/api/session").status_code == 200 and other.get("/api/session").status_code == 401
    number = next(u["id"] for u in admin.get("/api/users").json() if u["name"] == "viewer")
    assert admin.patch(f"/api/users/{number}", json=dict(active=False)).status_code == 200
    assert viewer.get("/api/session").status_code == 401
    assert office.browser().post("/api/session", json=dict(name="viewer", password="another long password")).status_code == 401
    assert admin.delete("/api/session").status_code == 204 and admin.get("/api/session").status_code == 401
    late = office.browser("approver")
    with office.db.write() as con:
        con.execute("UPDATE sessions SET expires_at = '2000-01-01T00:00:00+00:00'")
    assert late.get("/api/session").status_code == 401


def test_no_password_and_no_session_token_is_stored(office):
    browser = office.browser("viewer")
    stored = b"".join(f.read_bytes() for f in office.settings.data.glob("secant.db*"))
    assert PASSWORD.encode() not in stored and browser.cookies["secant"].encode() not in stored


def test_the_cookie_is_out_of_reach_of_scripts(tmp_path):
    for https, name in ((False, "secant"), (True, "__Host-secant")):
        made = Office(tmp_path / str(https), https=https)
        said = TestClient(made.app, base_url="http://localhost").post("/api/session", json=dict(name="viewer", password=PASSWORD)).headers["set-cookie"]
        assert said.startswith(f"{name}=") and "HttpOnly" in said and "SameSite=strict" in said and ("Secure" in said) == https


# what comes in and goes out -----------------------------------------------------------------------------------------------------------------
def test_odd_requests_are_refused_in_plain_words(office):
    admin, investigator = office.browser("admin"), office.browser("investigator")
    refused = {
        413: [admin.post("/api/users", content=b"x" * 70_000, headers={"content-type": "application/json"})],
        422: [admin.post("/api/users", json=dict(name="a b", role="king", password=PASSWORD)), admin.post("/api/users", json=dict(name="ab", role="viewer", password="short")),
              admin.post("/api/users", json=dict(name="ab", role="viewer", password=PASSWORD, extra=1)), investigator.post("/api/projects/1/check", json=dict(day="tomorrow")),
              admin.post("/api/projects", json=dict(file="../../nowhere")), investigator.get("/api/knowledge", params=dict(q="x"))],
        404: [investigator.get("/api/incidents/' OR 1=1 --"), investigator.get("/api/runs/1"), investigator.get("/api/incidents/..%2f..%2fsecant.db"), investigator.get("/nothing.html")]}
    for status, answers in refused.items():
        for a in answers:
            assert a.status_code == status and set(a.json()) == {"error", "reference"} and a.headers["x-reference"] == a.json()["reference"], a.text


def test_search_words_are_words_and_not_commands(office):
    browser = office.browser("viewer")
    for q in ('" OR 1', "title:*", "NEAR(a b)", "schema contract drift", "'; DROP TABLE users; --"):
        assert browser.get("/api/knowledge", params=dict(q=q)).status_code == 200
    assert browser.get("/api/knowledge", params=dict(q="iam permission denied service account")).json()[0]["link"] == "05_auth_permissions_connectivity"


def test_every_answer_carries_the_safe_headers(waiting):
    office, incident = waiting
    browser = office.browser("viewer")
    for answer in (browser.get("/api/session"), browser.get(f"/api/incidents/{incident}"), browser.get("/api/nothing"), office.browser().get("/api/session"), browser.get("/")):
        assert "script-src 'self'" in answer.headers["content-security-policy"] and "unsafe" not in answer.headers["content-security-policy"]
        assert answer.headers["x-content-type-options"] == "nosniff" and answer.headers["x-frame-options"] == "DENY"
    assert browser.get(f"/api/incidents/{incident}").headers["cache-control"] == "no-store"


def test_secrets_from_the_logs_are_nowhere_in_the_service(waiting):
    office, incident = waiting
    browser = office.browser("viewer")
    package = browser.get(f"/api/incidents/{incident}/report.json")
    page = browser.get(f"/api/incidents/{incident}/report.html")
    assert "attachment" in page.headers["content-disposition"] and package.json()["package_id"]
    stored = b"".join(f.read_bytes() for f in office.settings.data.rglob("*") if f.is_file() and f.suffix != ".lock")
    assert b"REDACTED" in stored and b"retry after login failed" in stored  # the line was read, and masked
    for text in (stored, package.content, page.content, browser.get(f"/api/incidents/{incident}/trace").content):
        assert b"Zx81-kLm9-QqTz" not in text and b"ghp_abcdefghijklmnop" not in text


def test_what_broke_inside_stays_inside(office, monkeypatch):
    monkeypatch.setattr("service.knowledge.search", lambda *a: 1 / 0)
    answer = office.browser("viewer").get("/api/knowledge", params=dict(q="anything"))
    assert answer.status_code == 500 and "division" not in answer.text and answer.json()["reference"]


# runs that go wrong -------------------------------------------------------------------------------------------------------------------------
def test_a_run_that_breaks_ends_and_the_next_one_works(broken_shop, office, monkeypatch):
    project = office.project(broken_shop)
    with monkeypatch.context() as patch:
        patch.setattr(runs, "run_secant", lambda *a, **k: 1 / 0)
        failed = office.ended(office.runner.check(project, None, None))
    assert failed["state"] == "failed" and "internal error" in failed["message"] and "division" not in failed["message"]
    assert not office.browser("viewer").get("/api/incidents").json()
    assert office.ended(office.runner.check(project, None, None))["state"] == "incident"


def test_a_project_that_cannot_be_read_says_why_without_folder_names(broken_shop, office, tmp_path):
    folder = tmp_path / "shop"
    shutil.copytree(broken_shop, folder)
    project = office.project(folder)
    warehouse = next(folder.rglob("*.duckdb"))
    warehouse.write_bytes(b"this is not a database")
    failed = office.ended(office.runner.check(project, None, None))
    assert failed["state"] == "failed" and str(folder) not in failed["message"] and folder.as_posix() not in failed["message"]
    (folder / "secant.yaml").unlink()
    assert "does not exist" in office.ended(office.runner.check(project, None, None))["message"]


def test_one_run_at_a_time_for_each_project(broken_shop, office, monkeypatch):
    project, real = office.project(broken_shop), runs.check
    monkeypatch.setattr(runs, "check", lambda *a: (time.sleep(0.5), real(*a))[1])
    investigator = office.browser("investigator")
    first, second = (investigator.post(f"/api/projects/{project}/check", json={}) for _ in range(2))
    assert first.status_code == 202 and second.status_code == 409 and "already being looked at" in second.json()["error"]
    office.ended(first.json()["id"])


def test_a_restart_closes_what_was_cut_off_and_takes_up_what_waited(broken_shop, tmp_path):
    made = Office(tmp_path / "data")
    project = made.project(broken_shop)
    with made.db.write() as con:
        con.execute("INSERT INTO projects (name, file, added_at) VALUES ('other', 'gone', '2026-01-01')")
        con.execute("INSERT INTO runs (kind, project_id, state, created_at) VALUES ('check', 2, 'running', '2026-01-01')")
        con.execute("INSERT INTO runs (kind, project_id, state, created_at) VALUES ('check', ?, 'queued', '2026-01-01')", [project])
    with TestClient(made.app, base_url="http://localhost"):
        assert made.ended(1)["message"] == runs.CUT_OFF and made.ended(2)["state"] == "incident"
        with pytest.raises(RuntimeError, match="another Secant service"), TestClient(create_app(made.settings)):
            pass


def test_a_new_day_is_noticed_without_being_asked(broken_shop, tmp_path):
    made = Office(tmp_path / "data", watch_seconds=0.1)
    made.project(broken_shop)
    with made.db.write() as con:
        con.execute("INSERT INTO projects (name, file, added_at) VALUES ('broken', 'gone', '2026-01-01')")
    with TestClient(made.app, base_url="http://localhost"):
        until = time.monotonic() + 60
        while time.monotonic() < until and not made.browser("viewer").get("/api/incidents").json():
            time.sleep(0.1)
        time.sleep(0.5)
    with made.db.read() as con:
        assert con.execute("SELECT COUNT(*) FROM runs WHERE state = 'incident'").fetchone()[0] == 1
        assert con.execute("SELECT COUNT(*) FROM incidents").fetchone()[0] == 1


# the database -------------------------------------------------------------------------------------------------------------------------------
def test_what_was_decided_and_logged_cannot_be_rewritten(waiting):
    office, incident = waiting
    approver = office.browser("approver")
    _decide(approver, incident, approver.post(f"/api/incidents/{incident}/review").json(), "reject")
    for statement in ("UPDATE audit SET actor = 'x'", "DELETE FROM audit", "UPDATE decisions SET decision = 'approve'", "DELETE FROM decisions", "UPDATE packages SET package = '{}'", "DELETE FROM packages"):
        with pytest.raises(sqlite3.IntegrityError), office.db.write() as con:
            con.execute(statement)


@pytest.mark.parametrize("statement", ["UPDATE audit SET detail = '{}' WHERE id = 3", "DELETE FROM audit WHERE id = 3", "UPDATE audit SET id = id + 1 WHERE id = (SELECT MAX(id) FROM audit)",
                                       "UPDATE audit SET at = '2020-01-01' WHERE id = (SELECT MAX(id) FROM audit)"])
def test_an_audit_line_changed_behind_our_back_is_found(office, statement):
    office.browser("viewer")
    with office.db.write() as con:
        for name in ("audit_stays", "audit_remains"):
            con.execute(f"DROP TRIGGER {name}")
        assert office.audit.first_broken_line(con) is None
        con.execute(statement)
        assert office.audit.first_broken_line(con) is not None


def test_the_key_of_the_audit_log_is_not_in_the_database(office):
    key = (office.settings.data / "audit.key").read_bytes()
    assert len(key) == 32 and all(key not in f.read_bytes() and key.hex().encode() not in f.read_bytes() for f in office.settings.data.glob("secant.db*"))
    office.browser("viewer")
    with office.db.read() as con:
        assert AuditLog(office.settings.data / "audit.key").first_broken_line(con) is None


def test_the_database_opens_twice_and_refuses_a_newer_one(tmp_path):
    first = Database(tmp_path / "d.db")
    assert first.version == Database(tmp_path / "d.db").version >= 1
    with pytest.raises(sqlite3.IntegrityError), first.write() as con:
        con.execute("INSERT INTO users (name, role, password, created_at) VALUES ('kept?', 'viewer', 'x', 'now')")
        con.execute("INSERT INTO users (name, role, password, created_at) VALUES ('ab', 'king', 'x', 'now')")
    with first.read() as con:
        assert con.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
        with pytest.raises(sqlite3.OperationalError):
            con.execute("DELETE FROM users")
    raw = sqlite3.connect(tmp_path / "d.db")
    raw.execute("PRAGMA user_version = 99")
    raw.close()
    with pytest.raises(RuntimeError, match="newer version"):
        Database(tmp_path / "d.db")
