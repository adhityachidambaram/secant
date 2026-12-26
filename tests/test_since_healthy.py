"""What changed after the last healthy run? Small incidents typed by hand, in which the change and the error share no word."""
from __future__ import annotations

import json

import pytest

from secant_court import concerns, court

DAYS = [f"2026-12-{d}" for d in range(15, 22)]
JOBS = dict(load_a=dict(inputs=[], outputs=["raw_a"], api="feed.example"), load_b=dict(inputs=[], outputs=["raw_b"], api="other.example"),
            build=dict(inputs=["raw_a", "raw_b"], outputs=["daily"]), report=dict(inputs=["daily"], outputs=[]))
NOISE = ("wifi", "2026-12-18T10:00:00", "Rotate the guest wifi password")


def _hear(tmp_path, error: str, changes: list[tuple[str, str, str]], failed: tuple[str, ...] = ("load_a", "load_b")) -> dict:
    runs = [dict(job=j, day=d, start=f"{d}T02:0{i}:00", status="FAILED" if d == DAYS[-1] and j in failed else "SUCCESS", error=error if d == DAYS[-1] and j in failed else "")
            for d in DAYS for i, j in enumerate(JOBS)]
    files = dict(alert=dict(id="A-1", node="report", day=DAYS[-1], fired_at=f"{DAYS[-1]}T06:00:00", kind="freshness"), jobs=JOBS, runs=runs, metrics={}, ledger={}, sql={},
                 changes=[dict(id=f"c{n}", at=at, kind="config", target=target, summary=text) for n, (target, at, text) in enumerate(changes)])
    for name, content in files.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(content), encoding="utf-8")
    return court.investigate(tmp_path)


def test_the_change_after_the_last_healthy_run_is_the_lead_whatever_its_words(tmp_path):
    pkg = _hear(tmp_path, "getaddrinfo EAI_AGAIN", [NOISE, ("resolver-asg", "2026-12-21T00:50:00", "Drop the lower bound on instances")])
    assert (pkg["root"], pkg["band"]) == ("change:c1", "LOW")
    assert pkg["suspects"]["change:c1"]["tests"]["T1h"][0] == "SUPPORTS" and "name resolution" in pkg["suspects"]["change:c1"]["tests"]["T1h"][1]


def test_a_recent_change_to_another_part_is_not_blamed(tmp_path):
    pkg = _hear(tmp_path, "invalid date: day 29 is out of range for month", [("wifi", "2026-12-21T00:50:00", "Rotate the guest wifi password")])
    assert not str(pkg["root"]).startswith("change:") and pkg["band"] == "LOW"


def test_when_the_error_says_nothing_the_last_change_comes_first(tmp_path):
    pkg = _hear(tmp_path, "step ended with status 9", [("alpha", "2026-12-20T20:00:00", "Release 8.4"), ("beta", "2026-12-21T01:10:00", "Release 2.0"), ("gamma", "2026-12-19T01:10:00", "Release 1.1")])
    assert (pkg["root"], pkg["band"]) == ("change:c1", "LOW")


@pytest.mark.parametrize("error, lead", [("x509: certificate has expired", True), ("getaddrinfo EAI_AGAIN", False)])
def test_only_a_fault_that_can_wait_points_to_an_old_change(tmp_path, error, lead):
    old = ("acme-client", "2026-12-16T09:00:00", "Issue from the new authority") if lead else ("resolver-asg", "2026-12-16T09:00:00", "Drop the lower bound on instances")
    pkg = _hear(tmp_path, error, [old, ("grafana", "2026-12-21T01:00:00", "New colours")])
    assert (pkg["root"] == "change:c0") is lead and pkg["band"] == "LOW"


def test_a_change_to_one_job_is_not_blamed_for_a_failure_it_cannot_reach(tmp_path):
    pkg = _hear(tmp_path, "step ended with status 9", [("load_a", "2026-12-21T01:00:00", "Other batch size"), ("beta", "2026-12-20T23:10:00", "Release 2.0")])
    assert pkg["root"] == "change:c1"


def test_a_change_on_the_service_a_job_uses_is_on_the_map(tmp_path):
    pkg = _hear(tmp_path, "step ended with status 9", [("feed.example", "2026-12-21T01:00:00", "Release 2.0"), NOISE], failed=("load_a",))
    assert pkg["root"] == "change:c0" and pkg["suspects"]["change:c0"]["tests"]["T2"][0] == "SUPPORTS"


def test_a_shared_playbook_is_no_link_when_the_error_names_another_part(tmp_path):
    pkg = _hear(tmp_path, "x509: certificate signed by unknown authority", [("wifi", "2026-12-21T00:10:00", "Rotate the guest wifi password"), ("pki", "2026-12-20T22:00:00", "Serve the chain from the edge")])
    assert (pkg["root"], pkg["band"]) == ("change:c1", "LOW")


def test_every_concern_says_what_it_is_called_and_how_it_fails():
    known = concerns.concerns()
    assert len({c.name for c in known}) == len(known) and all(c.parts and c.errors and c.said for c in known)
    assert all(part == part.lower() and part.isalnum() for c in known for part in c.parts)
    assert set(concerns.of_errors(e for e in ("", "no route to host", "ErrImagePull"))) == {"network paths", "images and packages"}


@pytest.mark.parametrize("text, order", [("Simplify the total expression", 0), ("Peak season surcharge of 3 percent, agreed with finance", 2), ("Read the rate as a fraction", 1),
                                         ("Simplify discount handling", 0)])
def test_a_change_that_promised_nothing_is_the_greater_surprise(text, order):
    assert concerns.surprise(text) == order


@pytest.mark.parametrize("error, text", [("lookup failed because the resolver did not answer", "Nicer message for: lookup failed because the resolver did not answer"),
                                         ("PERMISSION_DENIED on the archive", "Grant read permission to the nightly identity")])
def test_a_text_that_quotes_the_error_or_grants_what_was_missing_is_no_lead(tmp_path, error, text):
    pkg = _hear(tmp_path, error, [("docs", "2026-12-21T00:50:00", text)])
    assert not str(pkg["root"]).startswith("change:")


def test_the_answer_says_that_the_reach_of_its_lead_is_not_known(tmp_path):
    pkg = _hear(tmp_path, "getaddrinfo EAI_AGAIN", [("resolver-asg", "2026-12-21T00:50:00", "Drop the lower bound on instances")])
    assert pkg["root"] == "change:c0" and any("outside the lineage map" in m for m in pkg["missing_evidence"])


LOST = "cannot reach the resolver at the edge"


@pytest.mark.parametrize("second, linked", [("Drop the lower bound on instances", True), ("Move the edge cache to another rack", False)])
def test_one_shared_word_counts_only_for_the_only_change_that_has_one(tmp_path, second, linked):
    """The first change shares one word with the error. When another one does as well, a word decides nothing."""
    pkg = _hear(tmp_path, LOST, [("alpha", "2026-12-21T00:50:00", "Restart the resolver"), ("beta", "2026-12-21T00:40:00", second)])
    said = pkg["suspects"]["change:c0"]["tests"]["LINK"][1]
    assert said.endswith("and no other recorded change does") is linked and said.endswith(": a hint") is not linked


def _used_by(tmp_path, content) -> dict:
    (tmp_path / "used_by.json").write_text(json.dumps(content), encoding="utf-8")
    return _hear(tmp_path, "step ended with status 9", [("alpha", "2026-12-20T20:00:00", "Release 8.4"), ("beta", "2026-12-21T01:10:00", "Release 2.0")])


def test_who_uses_a_part_settles_which_change_can_have_caused_it(tmp_path):
    pkg = _used_by(tmp_path, dict(alpha=["load_a", "load_b"], beta=[]))
    assert pkg["root"] == "change:c0" and pkg["suspects"]["change:c1"]["verdict"] == "CLEARED"
    assert "as stated in used_by.json" in pkg["suspects"]["change:c1"]["tests"]["T2"][1] and pkg["suspects"]["change:c0"]["tests"]["T2"][0] == "SUPPORTS"


@pytest.mark.parametrize("content", [["alpha"], dict(alpha="load_a"), dict(beta=["a job nobody knows"])])
def test_an_unreadable_list_of_users_is_reported_and_ignored(tmp_path, content):
    pkg = _used_by(tmp_path, content)
    assert pkg["root"] == "change:c1" and any("used_by.json" in f for f in pkg["injection_flags"])
