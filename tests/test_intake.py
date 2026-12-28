"""Files handed in one by one: each is written as it comes, told apart by its first bytes, and belongs to nobody else."""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import shutil
import time
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from service import intake
from service.app import create_app, new_user
from service.settings import Settings

ROOT = Path(__file__).resolve().parent.parent
LOOSE = ROOT / "tests" / "handwritten" / "loose_files"
PASSWORD = "a-long-test-password"


@pytest.fixture
def office(tmp_path):
    app = create_app(Settings(data=tmp_path / "data", hosts=["localhost"], level=2))
    for name, role in (("ida", "investigator"), ("ivo", "investigator"), ("vera", "viewer")):
        new_user(app.state.db, app.state.audit, name, role, PASSWORD, "test")

    def browser(name: str) -> TestClient:
        client = TestClient(app, base_url="http://localhost")
        client.headers["X-CSRF-Token"] = client.post("/api/session", json=dict(name=name, password=PASSWORD)).json()["csrf"]
        return client
    with TestClient(app, base_url="http://localhost"):
        yield browser


@pytest.fixture
def ida(office):
    return office("ida")


def _put(client, at: str, path: str, blob: bytes):
    return client.put(f"/api/intake/{at}/files", params=dict(path=path), content=blob)


def _finished(client, answer) -> dict:
    assert answer.status_code == 202, answer.text
    for _ in range(600):
        run = client.get(f"/api/runs/{answer.json()['id']}").json()
        if run["state"] not in ("queued", "running"):
            return run
        time.sleep(0.05)
    raise AssertionError("the run did not end")


def _zip(**files: bytes) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for name, blob in files.items():
            z.writestr(name, blob)
    return out.getvalue()


def test_files_are_taken_one_by_one_and_investigated(ida, tmp_path):
    at = ida.post("/api/intake").json()["id"]
    for p in sorted(LOOSE.iterdir()):
        answer = _put(ida, at, f"export/{p.name}", p.read_bytes())
        assert answer.status_code == 201, answer.text
        taken = answer.json()
        assert taken["readable"] and taken["path"] == f"export/{p.name}" and taken["bytes"] == p.stat().st_size and taken["sha256"] == hashlib.sha256(p.read_bytes()).hexdigest()
    run = _finished(ida, ida.post(f"/api/intake/{at}/start", json={}))
    assert run["state"] == "incident", run["message"]
    assert not list((tmp_path / "data" / "intake").glob("*")), "nothing is left behind"
    assert ida.post(f"/api/intake/{at}/start", json={}).status_code == 404, "an intake starts once"


def test_a_description_alone_is_enough_when_it_says_what_happened_and_when(ida):
    at = ida.post("/api/intake").json()["id"]
    text = (ROOT / "tests" / "handwritten" / "a_note" / "what_happened.md").read_text(encoding="utf-8")
    run = _finished(ida, ida.post(f"/api/intake/{at}/start", json=dict(description=text)))
    assert run["state"] == "incident", run["message"]
    found = ida.get(f"/api/runs/{run['id']}/breakdown").json()
    assert found["files"][0]["file"] == intake.DESCRIPTION and any(m["where"] == dict(file=intake.DESCRIPTION, line=14) for m in found["moments"])


def test_a_description_beside_files_does_not_change_what_the_files_say(ida):
    at = ida.post("/api/intake").json()["id"]
    for p in LOOSE.iterdir():
        _put(ida, at, p.name, p.read_bytes())
    run = _finished(ida, ida.post(f"/api/intake/{at}/start", json=dict(description="Orders stopped arriving this morning, please look.")))
    incident = ida.get(f"/api/incidents/{run['incident_id']}").json()
    assert incident["root"].startswith("access:"), "the answer the files give without it, see test_handwritten_incidents.py"


def test_a_large_file_goes_to_disk_and_not_through_the_json_limit(ida, monkeypatch):
    at, line = ida.post("/api/intake").json()["id"], b"2026-12-21T09:00:00 INFO orders-ingest handled 512 messages in 1.2s\n"
    blob = line * (25_000_000 // len(line))
    answer = _put(ida, at, "big.log", blob)
    assert answer.status_code == 201 and answer.json()["bytes"] == len(blob) and answer.json()["sha256"] == hashlib.sha256(blob).hexdigest()


def test_the_limits_hold_for_one_file_for_all_together_and_for_their_number(ida, monkeypatch):
    at = ida.post("/api/intake").json()["id"]
    monkeypatch.setattr(intake, "LARGEST_FILE", 100)
    assert _put(ida, at, "a.log", b"x" * 101).status_code == 413
    monkeypatch.setattr(intake, "MOST_BYTES", 150)
    assert _put(ida, at, "a.log", b"x" * 100).status_code == 201
    assert _put(ida, at, "b.log", b"y" * 51).status_code == 413
    assert _put(ida, at, "a.log", b"z" * 60).status_code == 201, "a file that takes the place of another counts once"
    assert _put(ida, at, "b.log", b"y" * 51).status_code == 201
    monkeypatch.setattr(intake, "MOST_FILES", 2)
    assert _put(ida, at, "c.log", b"").status_code == 422


def test_no_other_route_takes_more_than_before(ida):
    assert ida.post("/api/intake", content=b"x" * 100_000).status_code == 413
    assert ida.put("/api/intake/../users/files", content=b"x" * 100_000).status_code in (404, 405, 413)


@pytest.mark.parametrize("name", ["../evil.txt", "a/../../b.csv", "/etc/passwd", "c:/windows/x.txt", "a/b/c/d/e.txt"])
def test_a_name_can_not_leave_the_intake(ida, name, tmp_path):
    at = ida.post("/api/intake").json()["id"]
    assert _put(ida, at, name, b"text").status_code == 422
    assert not [p for p in (tmp_path / "data" / "intake").rglob("*") if p.is_file() and p.name != "about.json"]


def test_a_file_and_a_folder_of_one_name_are_refused_and_not_a_crash(ida):
    at = ida.post("/api/intake").json()["id"]
    assert _put(ida, at, "logs", b"text").status_code == 201
    assert _put(ida, at, "logs/a.txt", b"text").status_code == 422
    assert _put(ida, at, "b/c.txt", b"text").status_code == 201
    assert _put(ida, at, "b", b"text").status_code == 422


def test_an_intake_belongs_to_one_person_and_a_viewer_opens_none(office):
    ida, ivo, vera = office("ida"), office("ivo"), office("vera")
    at = ida.post("/api/intake").json()["id"]
    _put(ida, at, "a.log", b"text")
    assert _put(ivo, at, "b.log", b"text").status_code == 404
    assert ivo.delete(f"/api/intake/{at}/files", params=dict(path="a.log")).status_code == 404
    assert ivo.post(f"/api/intake/{at}/start", json={}).status_code == 404
    assert vera.post("/api/intake").status_code == 403
    ida.headers.pop("X-CSRF-Token")
    assert _put(ida, at, "b.log", b"text").status_code == 403


def test_a_file_can_be_taken_out_and_copies_are_named(ida):
    at = ida.post("/api/intake").json()["id"]
    assert _put(ida, at, "a.log", b"same text").json()["same_as"] is None
    assert _put(ida, at, "b.log", b"same text").json()["same_as"] == "a.log"
    assert _put(ida, at, "a.log", b"same text").json()["same_as"] == "b.log", "a file is no copy of itself"
    assert ida.delete(f"/api/intake/{at}/files", params=dict(path="a.log")).status_code == 204
    assert ida.delete(f"/api/intake/{at}/files", params=dict(path="a.log")).status_code == 404
    assert _put(ida, at, "c.log", b"same text").json()["same_as"] == "b.log"


def test_an_empty_intake_does_not_start(ida):
    at = ida.post("/api/intake").json()["id"]
    assert ida.post(f"/api/intake/{at}/start", json=dict(description="   ")).status_code == 422


@pytest.mark.parametrize("name, blob, kind, readable", [
    ("alert.json", b"{}", "JSON", True), ("shot.log", b"\x89PNG\r\n\x1a\n....", "picture", False), ("scan.txt", b"%PDF-1.7 ...", "PDF", False),
    ("trace.csv", b"\xd4\xc3\xb2\xa1\x02\x00", "network capture", False), ("tool.log", b"MZ\x90\x00\x03", "program", False), ("mz.txt", b"MZ is a word here", "text", True),
    ("bundle.dat", _zip(a=b"text"), "ZIP archive", True), ("sheet.xlsx", _zip(a=b"text"), "Office file", False), ("app.log.gz", gzip.compress(b"text"), "compressed file", True),
    ("rows.parquet", b"PAR1....", "Parquet table", True), ("rows.bin", b"PAR1....", "Parquet table", False), ("empty.log", b"", "empty", False), ("core", b"a\0b", "unknown binary file", False),
    ("wide.txt", "Zeile".encode("utf-16"), "text", True)])
def test_a_file_is_told_by_its_first_bytes_and_not_by_its_name(name, blob, kind, readable):
    said = intake.look(name, blob)
    assert said[:2] == (kind, readable) and (readable or said[2]), "what can't be read says why"


def test_forgotten_intakes_are_removed_and_nobody_holds_more_than_a_few(office, tmp_path):
    ida, ivo, home = office("ida"), office("ivo"), tmp_path / "data" / "intake"
    theirs = ivo.post("/api/intake").json()["id"]
    mine = [ida.post("/api/intake").json()["id"] for _ in range(intake.OPEN_AT_ONCE + 2)]
    assert {f.name for f in home.iterdir()} == {theirs, *mine[-intake.OPEN_AT_ONCE:]}
    about = json.loads((home / theirs / "about.json").read_text())
    (home / theirs / "about.json").write_text(json.dumps(about | dict(at=about["at"] - intake.KEPT_SECONDS - 1)))
    ida.post("/api/intake")
    assert not (home / theirs).exists()


def test_a_broken_arrival_leaves_nothing(ida, tmp_path):
    at = ida.post("/api/intake").json()["id"]

    def cut_off():
        yield b"half"
    answer = ida.put(f"/api/intake/{at}/files", params=dict(path="a.log"), content=cut_off(), headers={"content-length": "400"})
    assert answer.status_code == 422 and "whole" in answer.json()["error"]
    folder = tmp_path / "data" / "intake" / at
    assert not [p for p in folder.rglob("*") if p.is_file() and p.name != "about.json"]
    assert _put(ida, at, "a.log", b"text").status_code == 201, "the name is free again"
    shutil.rmtree(folder)
    assert _put(ida, at, "a.log", b"text").status_code == 404
