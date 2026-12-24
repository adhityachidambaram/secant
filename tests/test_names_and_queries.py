"""How the reader matches names: the same table is written in many ways, and two tables can share their last name."""
from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pytest

from ingest.anything import read_any
from ingest.anything.entities import Entities
from ingest.anything.sources import open_all
from secant_court import court


@pytest.mark.parametrize("known, said, same", [
    ("raw.orders", "mart.orders", False),
    ("raw.orders", "orders", True),
    ("orders", "shop.raw.orders", True),
    ("raw.orders", "shop.raw.orders", True),
    ("shop.raw.orders", "raw.orders", True),
    ("east.raw.orders", "west.raw.orders", False),
    ("model.shop.orders", '"shop"."main"."orders"', True),
    ("source.shop.raw.orders", "raw.orders", True),
    ("raw.orders", "`shop.raw.orders`", True),
    ("raw.orders", "projects/p/datasets/raw/tables/orders", True),
    ("load_orders", "dags/daily/load_orders.py", True),
    ("orders", "dashboard:orders", False),
])
def test_one_table_has_many_spellings_and_two_tables_stay_two(known, said, same):
    names = Entities()
    names.add(known)
    assert (names.find(said) is not None) == same


def test_an_ambiguous_name_is_not_guessed():
    names = Entities()
    assert [names.add(n) for n in ("raw.orders", "staging.orders", "mart.orders")] == ["raw.orders", "staging.orders", "mart.orders"]
    assert names.find("orders") is None and names.find("shop.staging.orders") == "staging.orders"


@pytest.mark.parametrize("sql, wanted", [
    ("SELECT * FROM orders", "SELECT * FROM orders"),
    ("SELECT * FROM `shop.sales.orders` o", 'SELECT * FROM "orders" o'),
    ('SELECT * FROM "shop"."sales"."orders"', 'SELECT * FROM "orders"'),
    ("SELECT * FROM raw.fees JOIN mart.fees f USING (id)", 'SELECT * FROM "raw.fees" AS "fees" JOIN "mart.fees" f USING (id)'),
    ("SELECT EXTRACT(YEAR FROM o.day) FROM orders o", "SELECT EXTRACT(YEAR FROM o.day) FROM orders o"),
    ("SELECT * FROM UNNEST([1, 2])", "SELECT * FROM UNNEST([1, 2])"),
    ("SELECT * FROM {{ source('raw', 'orders') }} WHERE x = 1", "SELECT * FROM orders WHERE x = 1"),
])
def test_a_query_is_written_as_the_copy_can_run_it(sql, wanted):
    names = Entities()
    names.rows_of(["orders", "raw.fees", "mart.fees"])
    assert names.query(sql) == wanted


def _shop(folder: Path) -> None:
    """raw.orders and mart.orders in one BigQuery project. The last edit of the query leaves out every order with a coupon."""
    folder.mkdir()
    before = "SELECT o.day, ROUND(SUM(o.amount), 2) AS revenue FROM `shop.raw.orders` o GROUP BY 1"
    after = before.replace(" GROUP", " WHERE o.coupon IS NULL GROUP")
    days = [f"2026-11-{d:02d}" for d in range(1, 15)]
    with duckdb.connect(str(folder / "warehouse.duckdb")) as con:
        con.execute("CREATE SCHEMA raw; CREATE SCHEMA mart; CREATE TABLE raw.orders (id INTEGER, day DATE, amount DOUBLE, coupon VARCHAR)")
        con.executemany("INSERT INTO raw.orders VALUES (?, ?, ?, ?)", [(100 * d + i, day, 10.0 + i + d % 3, "SAVE" if i % 4 == 0 else None) for d, day in enumerate(days) for i in range(40)])
        con.execute(f"CREATE TABLE mart.orders AS {before.replace('`shop.raw.orders`', 'raw.orders')}")
        ledger = dict(con.execute("SELECT CAST(day AS VARCHAR), revenue FROM mart.orders").fetchall())
        con.execute(f"DELETE FROM mart.orders WHERE day = '{days[-1]}'")
        con.execute(f"INSERT INTO mart.orders SELECT * FROM ({after.replace('`shop.raw.orders`', 'raw.orders')}) WHERE day = '{days[-1]}'")
        shown = con.execute(f"SELECT revenue FROM mart.orders WHERE day = '{days[-1]}'").fetchone()[0]
    bundle = dict(
        incident=dict(id="INC-9", title=f"mart.orders shows {shown}, finance has {ledger[days[-1]]}", detected_at=f"{days[-1]}T09:00:00Z", severity="high", table="shop.mart.orders", observed=shown, expected=ledger[days[-1]]),
        jobs=[dict(name="load_orders", outputs=["shop.raw.orders"]), dict(name="build_orders", inputs=["shop.raw.orders"], outputs=["shop.mart.orders"], sql=after)],
        runs=[dict(job=j, status="SUCCESS", started_at=f"{d}T0{h}:00:00Z", day=d) for d in days for h, j in ((5, "load_orders"), (6, "build_orders"))],
        changes=[dict(id="c-1", time=f"{days[-2]}T18:00:00Z", summary="Clean up build_orders", target="build_orders", before=before, after=after),
                 dict(id="c-2", time=f"{days[-2]}T17:00:00Z", summary="More memory for load_orders", target="load_orders", before="2Gi", after="4Gi")],
        logs=[dict(time=f"{d}T06:01:00Z", level="INFO", job="build_orders", message="wrote 1 row for the day") for d in days],
        ledger=ledger)
    (folder / "incident.json").write_text(json.dumps(bundle), encoding="utf-8")


def test_two_schemas_with_the_same_table_name_are_kept_apart_up_to_the_verdict(tmp_path):
    _shop(tmp_path / "in")
    out = read_any(tmp_path / "in", tmp_path / "out")
    jobs = json.loads((out / "jobs.json").read_text(encoding="utf-8"))
    assert jobs["build_orders"]["inputs"] == ["raw.orders"] and jobs["build_orders"]["outputs"] == ["mart.orders"]
    with duckdb.connect(str(out / "snapshot.duckdb"), read_only=True) as con:
        assert {r[0] for r in con.execute("SELECT table_name FROM duckdb_tables()").fetchall()} == {"raw.orders", "mart.orders"}
    found = court.investigate(out)
    assert (found["verdict"], found["root"], found["band"]) == ("ROOT_CAUSE", "change:c-1", "HIGH")


def test_a_commit_as_github_lists_it_is_one_change(tmp_path):
    (tmp_path / "commits.json").write_text(json.dumps([dict(sha="ab" * 20, commit=dict(author=dict(name="Dev", date="2026-11-13T18:00:00Z"), message="Clean up orders", tree=dict(sha="cd" * 20)),
                                                            author=dict(login="dev", id=7), parents=[dict(sha="ef" * 20)], stats=dict(total=2, additions=1, deletions=1),
                                                            files=[dict(filename="models/orders.sql", status="modified", patch="@@ -1 +1 @@\n-select 1\n+select 2")])]), encoding="utf-8")
    records = open_all(tmp_path).records
    assert len(records) == 1 and {"sha", "commit.message", "commit.author.date", "files"} <= set(records[0].value)


def test_an_envelope_keeps_what_its_content_does_not_say(tmp_path):
    (tmp_path / "events.json").write_text(json.dumps([dict(id="chg-1", type="config.changed", time="2026-11-13T18:00:00Z", target="load_orders", data=dict(old=1, new=2))]), encoding="utf-8")
    record, = open_all(tmp_path).records
    assert record.value == dict(id="chg-1", target="load_orders", time="2026-11-13T18:00:00Z", old=1, new=2) and record.where[-1] == "config_changed"
