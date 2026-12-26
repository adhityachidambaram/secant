"""Evidence as real systems write it: other column types, values that can't be read, times with a zone. One bad value costs that value, not the investigation."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import duckdb
import pytest

from bench.scenarios import forge
from ingest.anything import NotAnIncident, read_any
from secant_court import court
from secant_court.bundle import Bundle, BundleError, quoted
from secant_court.db import connect, zone


@pytest.fixture(scope="module")
def case(tmp_path_factory) -> tuple[Path, dict, dict]:
    folder = tmp_path_factory.mktemp("case") / "native"
    key = forge.build(folder, 31, "sql_change", n_decoys=2)
    return folder, key, court.investigate(folder)


def _copy(case: tuple[Path, dict, dict], out: Path) -> Path:
    return Path(shutil.copytree(case[0], out / "copy"))


def _edit(folder: Path, name: str, change) -> None:
    file = folder / f"{name}.json"
    data = json.loads(file.read_text(encoding="utf-8"))
    change(data)
    file.write_text(json.dumps(data), encoding="utf-8")


@pytest.mark.parametrize("found, wanted", [("VARCHAR", "DATE"), ("VARCHAR", "TIMESTAMP"), ("VARCHAR", "TIMESTAMPTZ"), ("DOUBLE", "DECIMAL(18,4)")])
def test_times_with_a_zone_mean_the_same_everywhere(case, tmp_path, found, wanted):
    """The same rows in the column types of other warehouses give the same answer, on a computer in any time zone."""
    folder = _copy(case, tmp_path)
    with connect(str(folder / "snapshot.duckdb")) as con:
        for table, column in con.execute("SELECT table_name, column_name FROM duckdb_columns() WHERE NOT internal AND data_type = ?", [found]).fetchall():
            if found == "VARCHAR" and con.execute(f"SELECT COUNT(*) FROM {quoted(table)} WHERE NOT regexp_matches({quoted(column)}, '^\\d{{4}}-\\d{{2}}-\\d{{2}}$')").fetchone()[0]:
                continue
            con.execute(f"ALTER TABLE {quoted(table)} ALTER {quoted(column)} TYPE {wanted}")
        assert con.execute("SELECT COUNT(*) FROM duckdb_columns() WHERE NOT internal AND data_type IN (?, ?)", [wanted, "TIMESTAMP WITH TIME ZONE" if wanted == "TIMESTAMPTZ" else wanted]).fetchone()[0]
    answer = court.investigate(folder)
    assert (answer["verdict"], answer["root"], answer["band"]) == (case[2]["verdict"], case[2]["root"], case[2]["band"]) == ("ROOT_CAUSE", case[1]["cause"], "HIGH")
    with Bundle(folder) as b:
        assert zone(b.con()) == "UTC"


def _first(d: dict) -> str:
    return next(iter(d))


@pytest.mark.parametrize("name, change", [
    ("metrics", lambda m: m[_first(m)].update({day: "n/a" for day in list(m[_first(m)])[:2]})),
    ("metrics", lambda m: [days[day].update(rows=None) for days in m.values() for day in list(days)[:1]]),
    ("metrics", lambda m: [days[day].update(mean="unknown") for days in m.values() for day in days]),
    ("runs", lambda r: r[0].update(start={"seconds": 5})),
    ("runs", lambda r: r[1].update(job=["a", "b"])),
    ("changes", lambda c: c.append(dict(id="late", at="yesterday", target="x", summary="A change without a time"))),
    ("changes", lambda c: c.append(dict(id={"a": 1}, at="2026-12-01T00:00:00"))),
    ("jobs", lambda j: j[_first(j)].update(inputs=[{"table": "x"}, None])),
    ("ledger", lambda d: d.update({"2026-12-01": "n/a", "2026-12-02": None})),
])
def test_an_unreadable_value_costs_that_value_and_not_the_investigation(case, tmp_path, name, change):
    folder = _copy(case, tmp_path)
    _edit(folder, name, change)
    answer = court.investigate(folder)
    assert (answer["verdict"], answer["root"]) == ("ROOT_CAUSE", case[1]["cause"])


def test_what_was_left_out_is_reported(case, tmp_path):
    folder = _copy(case, tmp_path)
    _edit(folder, "ledger", lambda d: d.update({"2026-12-01": "n/a"}))
    _edit(folder, "metrics", lambda m: m[_first(m)].update({"2026-12-01": 7}))
    with Bundle(folder) as b:
        assert "ledger.json: no readable number for 2026-12-01" in b.flags and "metrics.json: 1 unreadable measurement(s) left out" in b.flags
        assert "2026-12-01" not in b.ledger


def test_an_alert_that_cannot_be_read_is_refused_with_the_field(case, tmp_path):
    folder = _copy(case, tmp_path)
    _edit(folder, "alert", lambda a: a.update(fired_at="soon"))
    with pytest.raises(BundleError, match="no usable value for: fired_at"):
        court.investigate(folder)


def test_reading_twice_into_one_folder_replaces_only_what_secant_made(tmp_path):
    (tmp_path / "in").mkdir()
    (tmp_path / "in" / "note.md").write_text("# Incident 7\n\nReported at 2026-12-20 08:00 UTC.\n\nload_orders failed: permission denied on bucket orders\n", encoding="utf-8")
    assert read_any(tmp_path / "in", tmp_path / "out") == read_any(tmp_path / "in", tmp_path / "out")
    (tmp_path / "mine").mkdir()
    (tmp_path / "mine" / "keep.txt").write_text("not yours", encoding="utf-8")
    with pytest.raises(NotAnIncident, match="already holds other files"):
        read_any(tmp_path / "in", tmp_path / "mine")
    assert [f.name for f in (tmp_path / "mine").iterdir()] == ["keep.txt"]


def test_without_the_time_zone_extension_times_stay_in_utc(tmp_path):
    """A computer without internet can't fetch DuckDB's time-zone extension; a connection must still open and read times as UTC."""
    from secant_court.db import connect, zone
    with connect(str(tmp_path / "x.duckdb")) as con:
        con.execute("CREATE TABLE t (moment TIMESTAMPTZ)")
        con.execute("INSERT INTO t VALUES ('2026-12-21 10:00:00+00')")
        assert zone(con) == "UTC"
        assert str(con.execute("SELECT moment::VARCHAR FROM t").fetchone()[0]).startswith("2026-12-21 10:00:00")
