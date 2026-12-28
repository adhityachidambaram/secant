"""Examiner report 8: when a log line says the ledger is unfinished and Secant agrees, the run must still give its answer, with the doubt written
into it, and the approval page must be drawn. Round 4 stopped there with an error on 15 of 24 such days."""
import json

from agent.graph import run_secant
from bench.scenarios import forge
from report.html_renderer import render_approval_html
from secant_court import court
from secant_court.bundle import Bundle
from secant_court.replay import final_job, run_sql
from tools.evidence_folder import load_bundle


def _unfinished(folder):
    alert = json.loads((folder / "alert.json").read_text(encoding="utf-8"))
    day = alert["day"]
    with Bundle(folder) as b:
        last = final_job(b)
        past = sorted({r["day"] for r in b.runs if r["day"] < day})[-14:]
        history = {d: v for d in past if (v := run_sql(b, b.sql[last], d)[0]) is not None}
        right = run_sql(b, b.sql[last], day)[0]
    part = round(right * 0.7, 2)
    (folder / "ledger.json").write_text(json.dumps({**history, day: part}), encoding="utf-8")
    (folder / "alert.json").write_text(json.dumps(dict(alert, observed=right, expected=part)), encoding="utf-8")
    with open(folder / "logs.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(dict(ts=f"{day}T02:05:00", node="finance_close", level="WARN", msg=f"finance ledger for {day} is still closing: 2 of 5 settlement batches not loaded")) + "\n")
    return len(history)


def test_an_unfinished_ledger_gives_an_answer_with_the_doubt_in_it(tmp_path, monkeypatch):
    folder = tmp_path / "case"
    forge.build(folder, 9, "pipeline_failure", false_alarm=True)
    assert _unfinished(folder) >= 3
    from secant_court import observe
    said = "a log line says so: \"finance ledger is still closing\". Check that the ledger for the day is complete"
    monkeypatch.setattr(observe, "ledger_in_doubt", lambda case: said)  # Secant agrees that the ledger is unfinished: the path that stopped round 4
    pkg = court.investigate(folder)
    assert pkg["outcome"] == "REPORT_AND_LEDGER_DISAGREE" and "still closing" in pkg["why"]
    assert pkg["verdict"] != "FALSE_ALARM" and pkg["band"] == "LOW"
    assert all(isinstance(c, dict) and {"check", "if_yes", "if_no"} <= set(c) for c in pkg.get("next_checks") or [])
    package, _, state = run_secant(load_bundle(folder), level=2)
    page = render_approval_html(package, state.evidence_store)
    assert "ledger" in page.lower()


def test_an_alert_and_a_map_alone_name_nothing(tmp_path):
    """Reports 6 and 8: with only an alert and a map of who depends on whom, the answer is "not enough evidence", whatever form the map has."""
    from pathlib import Path
    from ingest.anything.assemble import read_any
    alert = {"receiver": "oncall", "status": "firing", "alerts": [{"status": "firing", "labels": {"alertname": "HighErrorRate", "service": "checkout"},
                                                                     "annotations": {"summary": "checkout error rate above 5%"}, "startsAt": "2026-12-28T01:40:00Z"}]}
    for name, text in (("dependencies.csv", "caller,callee\nfrontend,checkout\ncheckout,payments\ncheckout,inventory\n"),
                       ("topology.json", json.dumps({"nodes": [{"id": n} for n in ("frontend", "checkout", "payments")], "edges": [{"source": "frontend", "target": "checkout"}, {"source": "checkout", "target": "payments"}]}))):
        folder = tmp_path / name
        folder.mkdir()
        (folder / "alert.json").write_text(json.dumps(alert), encoding="utf-8")
        (folder / name).write_text(text, encoding="utf-8")
        pkg = court.investigate(read_any(folder, tmp_path / f"{name}.out"))
        assert (pkg["verdict"], pkg["root"]) == ("INSUFFICIENT_EVIDENCE", None)
