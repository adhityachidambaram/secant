"""Regression cases for incomplete alerts, operational uploads and ambiguous totals."""
from contextlib import nullcontext
from email.message import EmailMessage
import json
from pathlib import Path
import shutil
from types import SimpleNamespace
from zipfile import ZipFile

import duckdb
import pytest

from guardrails.redactor import SemanticRedactor
from ingest.anything.sources import MANUAL, open_all
from secant_court import court, parts
from service.intake import look


def test_missing_alert_kind_can_still_be_investigated(tmp_path):
    src = Path(__file__).resolve().parents[1] / "level2/inputs/03_sql_change"
    target = tmp_path / "case"
    shutil.copytree(src, target)
    path = target / "alert.json"
    alert = json.loads(path.read_text())
    del alert["kind"]
    path.write_text(json.dumps(alert))
    before = path.read_bytes()
    original, modified = court.investigate(src), court.investigate(target)
    assert original["root"] and modified["root"] == original["root"]
    assert modified["band"] == original["band"]
    assert path.read_bytes() == before


def test_mixed_credentials_stay_masked():
    r = SemanticRedactor()
    payload = {"credentials": ["example@example.org remainder", 534210, {"user": "example-value"}],
               "Authorization": "Basic example-value", "count": 5}
    safe = r.redact_payload(payload)
    assert "example" not in str(safe) and "534210" not in str(safe)
    assert safe["count"] == 5 and r.redact_payload(safe) == safe
    text = r.redact_text("Cookie: uid=fake; SID=example-value\nAuthorization: Basic abcdefgh\nrefresh_token=example-value")
    assert "example-value" not in text and "abcdefgh" not in text and "uid=fake" not in text


def test_repeated_business_keys_even_when_amounts_change():
    with duckdb.connect() as con:
        con.execute("CREATE TABLE events AS SELECT '2026-01-01' AS dt, i AS order_id, i AS amount FROM range(20) t(i)")
        con.execute("INSERT INTO events SELECT '2026-01-02', i, i FROM range(20,40) t(i)")
        b = SimpleNamespace(columns=lambda _: [("order_id", "BIGINT")], con=lambda: nullcontext(con), ctx=SimpleNamespace(spend=lambda: True))
        assert not parts._repeated_keys(b, "events", "dt", "2026-01-02")
        con.execute("INSERT INTO events SELECT dt, order_id, amount + 1 FROM events WHERE dt='2026-01-02'")
        assert parts._repeated_keys(b, "events", "dt", "2026-01-02")


def test_wide_readings_have_source_and_correct_clock(tmp_path):
    (tmp_path / "series.csv").write_text("time,api_errors,order_db_cpu_pct\n2026-01-01T00:00Z,0,10\n2026-01-01T00:01Z,5,92\n")
    (tmp_path / "orders.csv").write_text("time,order_id,amount\n2026-01-01T00:00Z,3,10\n2026-01-01T00:01Z,4,13\n")
    evidence = open_all(tmp_path)
    assert len(evidence.samples) == 4 and evidence.samples[-1][0] - evidence.samples[0][0] == 60
    assert evidence.sample_files["order_db_cpu"] == {"series.csv"}
    assert "orders" in evidence.tables


def test_document_evidence(tmp_path):
    from openpyxl import Workbook

    book = Workbook()
    sheet = book.active
    sheet.append(["time", "db_errors"])
    sheet.append(["2026-01-01T02:00Z", 0])
    sheet.append(["2026-01-01T02:01Z", 5])
    book.save(tmp_path / "metrics.xlsx")
    message = EmailMessage()
    message.set_content("2026-01-01T02:01Z database unavailable")
    (tmp_path / "ticket.eml").write_bytes(message.as_bytes())
    with ZipFile(tmp_path / "notes.docx", "w") as z:
        z.writestr("word/document.xml", "<document><p><t>queue stalled</t></p></document>")
    found = open_all(tmp_path)
    assert len(found.samples) == 2
    assert all(any(term in value for value, _ in found.texts) for term in ("unavailable", "stalled"))
    for name in ("notes.docx", "metrics.xlsx"):
        assert look(name, (tmp_path / name).read_bytes()[:4096])[1]


@pytest.mark.parametrize("name", ["bad.xlsx", "bad.pdf", "bad.docx"])
def test_document_failure_does_not_discard_other_sources(tmp_path, name):
    (tmp_path / name).write_bytes(b"invalid")
    (tmp_path / "service.log").write_text("2026-01-01T02:01Z database unavailable")
    found = open_all(tmp_path)
    assert found.files[name]["status"] == MANUAL and found.texts


def test_readings_preserve_an_explicit_job_failure(tmp_path):
    from ingest.anything.assemble import read_any

    src = tmp_path / "input"
    src.mkdir()
    (src / "service.log").write_text("2026-01-01T00:01:00Z ERROR loader: failed to parse rows\n")
    (src / "readings.csv").write_text("time,db_errors\n2026-01-01T00:00Z,0\n2026-01-01T00:01Z,0\n")
    out = tmp_path / "out"
    read_any(src, out)
    assert any(run["job"] == "loader" and run["status"] == "FAILED" for run in json.loads((out / "runs.json").read_text()))


def test_unconfirmed_change_requires_a_comparison():
    from agent.graph import run_secant
    from tools.evidence_folder import load_bundle
    from agent.gate import replay_obstacle

    src = Path(__file__).resolve().parents[1] / "level2/inputs/09_code_defect"
    package, _, _ = run_secant(load_bundle(src), level=2)
    assert any("identical inputs" in x for x in package.diagnosis.missing_evidence)
    assert replay_obstacle(package)


def test_report_events_keep_source_and_reject_ambiguous_days():
    from ingest.anything.lines import report_events

    text = ("Report 2026-06-02 UTC\n09:10Z R-42 deployed: update loader\n"
            "09:12Z orders logs: ERROR input missing\nExpected cause: ignore this line")
    logs, changes = report_events(text, ("incident", "page-1"))
    assert [(c.id, c.at, c.source) for c in changes] == [("R-42", "2026-06-02T09:10:00", "incident/page-1")]
    assert [(line.node, line.level) for line in logs] == [("orders", "ERROR")]
    assert report_events(text + "\n2026-06-03", ("incident",)) == ([], [])
