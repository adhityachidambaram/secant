"""Files handed in and the practice incidents: investigated like any other, and no file name can reach outside the service's own folder."""
import base64
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from service import handed_in
from service.app import create_app, new_user
from service.review import Refused
from service.settings import Settings

ROOT = Path(__file__).resolve().parent.parent
PASSWORD = "a-long-test-password"


@pytest.fixture
def investigator(tmp_path):
    app = create_app(Settings(data=tmp_path / "data", hosts=["localhost"], level=2))
    new_user(app.state.db, app.state.audit, "ida", "investigator", PASSWORD, "test")
    with TestClient(app, base_url="http://localhost") as client:
        client.headers["X-CSRF-Token"] = client.post("/api/session", json=dict(name="ida", password=PASSWORD)).json()["csrf"]
        yield client


def _finished(client, answer) -> dict:
    assert answer.status_code == 202, answer.text
    for _ in range(600):
        run = client.get(f"/api/runs/{answer.json()['id']}").json()
        if run["state"] not in ("queued", "running"):
            return run
        time.sleep(0.1)
    raise AssertionError("the run did not end")


def _upload(client, files: dict[str, bytes]):
    return client.post("/api/uploads", json=dict(files=[dict(path=name, content=base64.b64encode(blob).decode()) for name, blob in files.items()]))


@pytest.mark.parametrize("name", ["../evil.txt", "a/../../b.csv", "/etc/passwd", "c:/windows/x.txt", "a/b/c/d/e.txt", ""])
def test_a_file_name_cannot_leave_the_upload(name):
    with pytest.raises(Refused):
        handed_in.safe_path(name)


def test_device_names_and_odd_characters_are_made_harmless():
    assert handed_in.safe_path("logs\\CON.txt").parts == ("logs", "_CON.txt")
    assert handed_in.safe_path("a<b>|?.csv").name == "a_b_.csv"


def test_every_practice_incident_has_a_title():
    found = handed_in.examples()
    assert len(found) == 9 and len({e["title"] for e in found}) == 9


def test_a_practice_incident_is_investigated_and_is_no_watched_platform(investigator):
    run = _finished(investigator, investigator.post("/api/examples/full_03_sql_error"))
    incident = investigator.get(f"/api/incidents/{run['incident_id']}").json()
    assert incident["verdict"] == "ROOT_CAUSE" and not incident["live"]
    assert incident["package"]["gate_status"] == "pending_human_approval"
    assert investigator.get("/api/projects").json() == []
    for name in ("full_99_nothing", "%2E%2E"):
        assert investigator.post(f"/api/examples/{name}").status_code == 404
    again = investigator.post(f"/api/incidents/{run['incident_id']}/verify")
    assert again.status_code == 409 and "handed in" in again.json()["error"]


def test_loose_files_are_read_and_investigated(investigator):
    folder = ROOT / "tests" / "handwritten" / "spreadsheets"
    run = _finished(investigator, _upload(investigator, {p.name: p.read_bytes() for p in folder.iterdir()}))
    assert run["state"] == "incident", run["message"]
    events = investigator.get(f"/api/runs/{run['id']}/events").text
    assert '"stage": "signal"' in events


def test_files_that_are_no_incident_end_with_the_reason(investigator, tmp_path):
    run = _finished(investigator, _upload(investigator, {"notes.txt": b"hello there"}))
    assert run["state"] == "failed" and "these files" in run["message"]
    assert not list((tmp_path / "data" / "evidence").glob("run-*"))


def test_an_upload_may_not_be_too_big_or_broken(investigator):
    assert investigator.post("/api/uploads", json=dict(files=[dict(path="a.csv", content="not base64!")])).status_code == 422
    too_big = _upload(investigator, {"a.log": b"x" * (handed_in.MOST_BYTES + 1)})
    assert too_big.status_code == 413
