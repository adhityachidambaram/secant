"""Review desk, round 5: S1, a chance number in the errors must not tie a harmless change to them; S2, an honest unusual day must not be
blamed on a job, while two faults that hide each other in the total are still found."""
import json
import re

import duckdb

from bench.scenarios import forge
from secant_court import court
from secant_court.bundle import Bundle
from secant_court.mechanism import echoed
from secant_court.replay import final_job, run_sql


def test_a_status_code_or_a_bare_number_does_not_tie_a_change_to_the_errors():
    harmless = dict(summary="Show more items on the landing page", before="max_items: 200", after="max_items: 500")
    assert echoed(harmless, ["upstream answered (status 500)"]) is None
    assert echoed(harmless, ["request failed after 500 tries"]) is None
    assert echoed(harmless, ["max items 500 exceeded on page load"]) == "500"
    assert echoed(dict(summary="Move the region", before="region: eu-west1", after="region: us-east1"), ["cannot reach us-east1"]) == "us-east1"


def _a_day_without_one_part(folder, made_up):
    """Today's rows of one part are gone. With made_up, another part's amounts grow so that the total still equals the ledger."""
    alert = json.loads((folder / "alert.json").read_text(encoding="utf-8"))
    day = alert["day"]
    with Bundle(folder) as b:
        sql = b.sql[final_job(b)].strip().rstrip(";")
        report = b.jobs[final_job(b)]["outputs"][0]
    amount, raw, at = re.search(r"SUM\(s\.(\w+)", sql).group(1), re.search(r"FROM (\w+) s\b", sql).group(1), re.search(r"^SELECT s\.(\w+) AS", sql).group(1)
    con = duckdb.connect(str(folder / "snapshot.duckdb"))
    group = next(c[0] for c in con.execute(f'DESCRIBE "{raw}"').fetchall() if c[1] == "VARCHAR" and c[0] != at
                 and 3 <= con.execute(f'SELECT COUNT(DISTINCT "{c[0]}") FROM "{raw}"').fetchone()[0] <= 8)
    parts = [v for v, in con.execute(f'SELECT DISTINCT "{group}" FROM "{raw}" ORDER BY 1').fetchall()]
    con.close()
    with Bundle(folder) as b:
        whole = run_sql(b, sql, day)[0]
    con = duckdb.connect(str(folder / "snapshot.duckdb"))
    con.execute(f'DELETE FROM "{raw}" WHERE CAST("{at}" AS VARCHAR) = ? AND "{group}" = ?', [day, parts[0]])
    con.close()
    with Bundle(folder) as b:
        short = run_sql(b, sql, day)[0]
    if made_up:
        con = duckdb.connect(str(folder / "snapshot.duckdb"))
        con.execute(f'UPDATE "{raw}" SET "{amount}" = "{amount}" * 2 WHERE CAST("{at}" AS VARCHAR) = ? AND "{group}" = ?', [day, parts[1]])
        con.close()
        with Bundle(folder) as b:
            doubled = run_sql(b, sql, day)[0]
        con = duckdb.connect(str(folder / "snapshot.duckdb"))
        con.execute(f'UPDATE "{raw}" SET "{amount}" = "{amount}" * ? WHERE CAST("{at}" AS VARCHAR) = ? AND "{group}" = ?', [(1 + (whole - short) / (doubled - short)) / 2, day, parts[1]])
        con.close()
    with Bundle(folder) as b:
        now = run_sql(b, sql, day)[0]
    con = duckdb.connect(str(folder / "snapshot.duckdb"))
    cols = [c[0] for c in con.execute(f'DESCRIBE "{report}"').fetchall()]
    con.execute(f'UPDATE "{report}" SET "{cols[1]}" = ? WHERE CAST("{cols[0]}" AS VARCHAR) = ?', [now, day])
    con.close()
    (folder / "ledger.json").write_text(json.dumps({day: now}), encoding="utf-8")
    keep = {k: v for k, v in alert.items() if k not in ("expected", "expected_from")}
    (folder / "alert.json").write_text(json.dumps(keep | dict(kind="other", summary="billed_total looks unusual for the day", observed=now, expected=now,
                                                              expected_from="settlement ledger")), encoding="utf-8")


def test_a_part_that_honestly_sold_nothing_is_not_blamed_on_a_job(tmp_path):
    forge.build(tmp_path / "honest", 9, "pipeline_failure", false_alarm=True)
    _a_day_without_one_part(tmp_path / "honest", made_up=False)
    pkg = court.investigate(tmp_path / "honest")
    assert pkg["root"] is None and pkg["verdict"] != "FALSE_ALARM" and pkg["severity"]["level"] == "UNKNOWN"


def test_a_part_gone_and_made_up_by_another_is_found(tmp_path):
    forge.build(tmp_path / "hidden", 9, "pipeline_failure", false_alarm=True)
    _a_day_without_one_part(tmp_path / "hidden", made_up=True)
    pkg = court.investigate(tmp_path / "hidden")
    assert pkg["verdict"] == "LIKELY_CAUSE" and pkg["outcome"] == "TOTAL_AGREES_PARTS_DO_NOT" and pkg["root"]


def test_the_first_line_says_why_it_cannot_tell(tmp_path):
    """Report 9: when the doubt is about the ledger or the parts, the summary's first line says so, never "no active incident"."""
    from agent.graph import run_secant
    from tools.evidence_folder import load_bundle
    for name, made_up in (("honest", False), ("hidden", True)):
        forge.build(tmp_path / name, 9, "pipeline_failure", false_alarm=True)
        _a_day_without_one_part(tmp_path / name, made_up=made_up)
        package, _, _ = run_secant(load_bundle(tmp_path / name), level=2)
        first = package.diagnosis.root_cause_summary
        assert not first.startswith("No active incident") and ("parts" in first or "ledger" in first)
