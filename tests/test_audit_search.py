"""The audit log can be searched, and searching never hides that a line was changed."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from service.app import create_app, new_user
from service.settings import Settings

PASSWORD = "a-long-test-password"


@pytest.fixture
def ada(tmp_path):
    app = create_app(Settings(data=tmp_path / "data", hosts=["localhost"], level=2, signal_seconds=0))
    for name, role in (("ada", "admin"), ("vera", "viewer")):
        new_user(app.state.db, app.state.audit, name, role, PASSWORD, "console")
    with app.state.db.write() as con:
        for actor, action, about, detail in (("ida", "comment written", "shop-1", {}), ("ida", "owner set", "shop-1", dict(owner="José")), ("anna", "decided: approve", "shop-2", dict(reason="100% sure_of it")), ("console", "server added", "db-1", {})):
            app.state.audit.add(con, actor, action, about, **detail)
    with TestClient(app, base_url="http://localhost") as client:
        client.app_ = app
        client.headers["X-CSRF-Token"] = client.post("/api/session", json=dict(name="ada", password=PASSWORD)).json()["csrf"]
        yield client


def _found(client, **asked) -> list[str]:
    page = client.get("/api/audit", params=asked)
    assert page.status_code == 200, page.text
    assert page.json()["found"] >= len(page.json()["lines"])
    return [f"{line['actor']} {line['action']}" for line in page.json()["lines"]]


def test_every_word_must_be_in_the_line_whatever_its_case(ada):
    assert _found(ada, words="SHOP-1 ida") == ["ida owner set", "ida comment written"]
    assert _found(ada, words="shop-1 anna") == []
    assert _found(ada, words="josé") == [] and _found(ada, words="José") == ["ida owner set"], "outside plain letters the case counts"


@pytest.mark.parametrize("sign", ["100% sure_of", "%", "_of"])
def test_signs_that_mean_something_to_a_database_are_only_signs_here(ada, sign):
    assert _found(ada, words=sign) == ["anna decided: approve"]


@pytest.mark.parametrize("trick", ["' OR 1=1 --", "\" OR \"\"=\"", "x'); DROP TABLE audit; --"])
def test_a_search_can_not_change_the_question(ada, trick):
    assert _found(ada, words=trick) == [] and _found(ada, who=trick) == [] and _found(ada, action=trick) == []
    assert ada.get("/api/audit").json()["first_broken_line"] is None


def test_by_person_by_kind_and_by_time(ada):
    page = ada.get("/api/audit").json()
    assert page["people"] == ["ada", "anna", "console", "ida"] and "decided: approve" in page["actions"] and page["found"] == len(page["lines"])
    assert _found(ada, who="ida") == ["ida owner set", "ida comment written"] and _found(ada, action="owner set") == ["ida owner set"]
    newest = page["lines"][0]["at"]
    assert _found(ada, until="2020-01-01T00:00:00Z") == [] and len(_found(ada, since="2020-01-01T00:00:00+05:30")) == page["found"]
    assert _found(ada, since=newest) == ["ada signed in"] and "ada signed in" not in _found(ada, until=newest)


def test_older_pages_keep_to_what_was_asked(ada):
    first = ada.get("/api/audit", params=dict(who="ida", limit=1)).json()
    second = ada.get("/api/audit", params=dict(who="ida", limit=1, before=first["lines"][0]["id"])).json()
    assert first["found"] == second["found"] == 2 and [p["lines"][0]["action"] for p in (first, second)] == ["owner set", "comment written"]


def test_a_changed_line_is_reported_even_when_the_search_leaves_it_out(ada):
    with ada.app_.state.db.write() as con:
        con.execute("DROP TRIGGER audit_stays")
        con.execute("UPDATE audit SET actor = 'nobody' WHERE action = 'owner set'")
    page = ada.get("/api/audit", params=dict(who="anna")).json()
    assert page["first_broken_line"] is not None and page["found"] == 1


def test_only_an_admin_may_search_and_a_long_question_is_refused(ada):
    assert ada.get("/api/audit", params=dict(words="x" * 101)).status_code == 422 and ada.get("/api/audit", params=dict(since="yesterday")).status_code == 422
    ada.post("/api/session", json=dict(name="vera", password=PASSWORD))
    assert ada.get("/api/audit", params=dict(words="ida")).status_code == 403
