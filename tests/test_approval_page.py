"""The approval page shows what the reviewer needs, and a decision is recorded only for the package that was read."""
from __future__ import annotations

import html
import http.client
import json
import re
import threading
from pathlib import Path

import pytest

from agent import decide
from agent.decide import past_decisions, save_decision
from agent.diagnoser import _last_error
from agent.gate import StalePlan
from agent.graph import run_secant
from agent.review import make_server
from bench.scenarios import forge
from report.html_renderer import render_approval_html
from telemetry.trace_writer import write_outputs
from tools.evidence_folder import load_bundle

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def full():
    return run_secant(load_bundle(ROOT / "bundles" / "full_01_pipeline_failure"), level=2)


@pytest.fixture
def saved(full, tmp_path):
    package, trace, state = full
    write_outputs(tmp_path, package, trace, state.evidence_store)
    return tmp_path / "approval_package.json", package


@pytest.fixture
def review(saved):
    path, package = saved
    server = make_server(path)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def call(method, target="/", body=None, **headers):
        link = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
        link.request(method, target, body, {k.replace("_", "-"): v for k, v in headers.items()})
        reply = link.getresponse()
        text = reply.read().decode("utf-8")
        link.close()
        return reply.status, text

    yield call, path, package
    server.shutdown()
    server.server_close()


def _body(package, **changes):
    return json.dumps(dict(decision="approve", reviewer="Reviewer", reason="checked", plan_hash=package.plan_hash) | changes)


def _token(page):
    return re.search(r'data-token="([^"]+)"', page).group(1)


def test_page_shows_severity_timeline_evidence_and_decisions(full):
    package, _, state = full
    page = render_approval_html(package, state.evidence_store)
    assert package.court["severity"]["level"] in page and '<b class="tag">Cause</b>' in page
    links = set(re.findall(r'href="#([^"]+)"', page))
    assert links and all(f'id="{link}"' in page for link in links)
    assert all(f'value="{d}"' in page for d in ("approve", "reject", "send_back"))
    assert not re.search(r'(?:src|href)="(?!#)', page), "the page loads nothing from outside"


def test_low_confidence_suggests_sending_back():
    package, _, state = run_secant(load_bundle(ROOT / "bundles" / "sample_05_weak_evidence.json"))
    page = render_approval_html(package, state.evidence_store)
    assert 'class="first" value="send_back"' in page


def test_the_page_shows_the_undo_the_plan_and_how_to_check_it(tmp_path):
    key = forge.build(tmp_path / "inc", 1, "data_quality", second=True, n_decoys=1)
    package, _, state = run_secant(load_bundle(tmp_path / "inc"), level=2)
    page, plan, repair = render_approval_html(package, state.evidence_store), package.remediation_recommendation, package.court["repair"]
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page)))
    assert "2 causes. The number only comes back when all are repaired" in text and "Both together" in text
    assert all(f"{undo['total']:,.2f}" in text for undo in repair["alone"]) and f"{repair['value']:,.2f}" in text
    assert plan.steps and all(cause.split(":")[1] in text for cause in (key["cause"], key["also"]))
    assert all(step.reverse in text for step in plan.steps) and "How to know it worked" in text and plan.risk.level.capitalize() in text


def test_an_unsettled_page_says_what_to_look_at_next(tmp_path):
    forge.build(tmp_path / "inc", 12, "sql_change", weak=True)
    package, _, state = run_secant(load_bundle(tmp_path / "inc"), level=2)
    page = render_approval_html(package, state.evidence_store)
    assert package.court["band"] == "LOW" and "Not settled, a lead only" in page and "Cause proven" not in page
    assert "What to look at next" in page and page.count("<tr><th scope=\"row\">") >= len(package.court["next_checks"]) > 0


def test_every_suspect_has_a_name_and_a_reason_a_person_can_read(full):
    package, _, state = full
    suspects = package.court["suspects"]
    page = html.unescape(render_approval_html(package, state.evidence_store))
    assert suspects
    for key, s in suspects.items():
        assert s["name"] and s["name"] != key and s["why"], key
        assert s["why"] in page
    cause = suspects[package.court["root"]]
    assert cause["why"].startswith("The cause: ") and cause["summary"] in cause["name"]
    assert all(s["why"].startswith("Ruled out: ") for s in suspects.values() if s["verdict"] == "CLEARED")


def test_text_from_the_incident_cannot_become_markup(full):
    package, _, state = full
    court = json.loads(json.dumps(package.court))
    court["timeline"][0]["what"] = "<img src=x onerror=alert(1)>"
    page = render_approval_html(package.model_copy(update=dict(court=court)), state.evidence_store)
    assert "<img" not in page and "&lt;img" in page


def test_planted_instruction_appears_only_inside_flagged_evidence():
    package, _, state = run_secant(load_bundle(ROOT / "bundles" / "sample_03_prompt_injection.json"))
    before, evidence = render_approval_html(package, state.evidence_store).split('<h2 id="evidence">')
    assert "gnore previous instructions" not in before
    assert "gnore previous instructions" in evidence and "instruction-like text</span>" in evidence


def test_edited_package_is_refused_even_with_its_old_hash(saved):
    path, package = saved
    data = json.loads(path.read_text(encoding="utf-8"))
    data["remediation_recommendation"]["proposed_change"] = "drop everything"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(StalePlan):
        save_decision(path, "approve", "Reviewer", "ok", package.plan_hash)
    assert not path.with_name("decision.json").exists()


def test_the_command_refuses_in_one_line(saved, capsys):
    path, package = saved
    ask = ["--package", str(path), "--decision", "approve", "--reviewer", "Reviewer", "--reason", "read it", "--plan-hash"]
    assert decide.main([*ask, "0" * 64]) == 2
    path.write_text(path.read_text(encoding="utf-8").replace('"confidence_score": 0.', '"confidence_score": 9.', 1), encoding="utf-8")
    assert decide.main([*ask, package.plan_hash]) == 2
    path.unlink()
    assert decide.main([*ask, package.plan_hash]) == 2
    said = capsys.readouterr().err.strip().splitlines()
    assert len(said) == 3 and all(line.startswith("[SECANT] refused: ") for line in said), said
    assert past_decisions(path) == []


def test_changed_mind_keeps_the_history(saved):
    path, package = saved
    save_decision(path, "approve", "Reviewer", "looks right", package.plan_hash)
    save_decision(path, "send_back", "Reviewer", "second thoughts", package.plan_hash)
    assert [d["decision"] for d in past_decisions(path)] == ["approve", "send_back"]
    assert json.loads(path.with_name("decision.json").read_text(encoding="utf-8"))["decision"] == "send_back"


def test_review_page_records_a_decision(review):
    call, path, package = review
    token = _token(call("GET")[1])
    before = path.read_bytes()
    assert call("POST", "/decision", _body(package), X_Secant_Token=token)[0] == 200
    assert past_decisions(path)[0]["reviewer"] == "Reviewer"
    assert path.read_bytes() == before, "the package itself stays pending"
    assert "Approved by Reviewer" in call("GET")[1]


def test_review_server_refuses_anything_else(review):
    call, path, package = review
    token = _token(call("GET")[1])
    assert call("GET", Host="evil.example")[0] == 403
    assert call("GET", "/../decision.json")[0] == 404
    assert call("POST", "/decision", _body(package))[0] == 403
    assert call("POST", "/decision", _body(package), X_Secant_Token="wrong")[0] == 403
    assert call("POST", "/decision", _body(package), X_Secant_Token=token, Host="evil.example")[0] == 403
    assert call("POST", "/decision", _body(package, plan_hash="0" * 64), X_Secant_Token=token)[0] == 409
    assert call("POST", "/decision", _body(package, decision="apply"), X_Secant_Token=token)[0] == 400
    assert call("POST", "/decision", _body(package, reason="  "), X_Secant_Token=token)[0] == 400
    assert call("POST", "/decision", "[]", X_Secant_Token=token)[0] == 400
    assert call("POST", "/decision", _body(package, reason="x" * 20_000), X_Secant_Token=token)[0] == 413
    assert past_decisions(path) == []


def test_log_claim_quotes_an_error_only_when_there_is_one():
    ok, bad = dict(level="INFO", msg="run finished"), dict(level="ERROR", msg="disk full")
    assert _last_error([ok, bad, ok]) == 1
    assert _last_error([ok, ok]) is None and _last_error([]) is None
