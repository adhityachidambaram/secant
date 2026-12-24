"""How long does an investigation take on a large platform? The demo company loses the same revenue again and again, each time as a bigger company.

  shipments  rows a day; about two weeks of them are copied and replayed
  models     other SQL models in the same repository, reading the same staging table; a quarter of them were edited on the day of the mistake

Both parts are timed: reading the platform (Git, warehouse, run list, logs, ledger) and the investigation itself. Each is done three times; the middle and the slowest time are kept.

python -m bench.scale --work runs/scale --out docs/results/scale.json"""
from __future__ import annotations

import argparse
import json
import shutil
import statistics
import time
from datetime import date
from pathlib import Path

import duckdb

from agent.graph import run_secant
from demo.shop import EDITS, LANES, MODELS, Shop
from ingest.__main__ import check
from tools.evidence_folder import load_bundle

SIZES = [(420, 0), (10_000, 0), (100_000, 0), (300_000, 0), (420, 100), (420, 400)]
TIMES = 3
OTHER = """-- Weight of lane {i}, for the planning team
SELECT
  ship_day,
  lane,
  COUNT(*) AS parcels,
  SUM(base_price) AS billed
FROM stg_shipments
WHERE customer_id % 150 = {i}
GROUP BY ship_day, lane
"""


class Company(Shop):
    def __init__(self, folder: Path, a_day: int, others: int) -> None:
        super().__init__(folder)
        self.a_day, self.others = a_day, others
        self.models = {**MODELS, **{f"plan_{i:03}": OTHER.format(i=i) for i in range(others)}}

    def _load(self, con: duckdb.DuckDBPyConnection, day: date) -> int:
        """The same kind of file as in the demo, written inside the warehouse so that a million rows take a second."""
        con.execute("DELETE FROM raw_shipments WHERE CAST(created_at AS DATE) = ?", [day])
        pick = lambda salt, n: f"(hash(i, '{day}', {salt}) % {n})::INTEGER"
        con.execute(f"""INSERT INTO raw_shipments
            SELECT 'S{day:%m%d}-' || i, TIMESTAMP '{day} 06:00:00' + INTERVAL 1 MINUTE * {pick(1, 900)}, 1 + {pick(2, 150)}, lane, base, CASE WHEN {pick(3, 10)} < 7 THEN ROUND(base * 0.1, 2) END,
                   CASE WHEN {pick(4, 25)} = 0 THEN 'CANCELLED' ELSE 'DELIVERED' END, 'customer@mail.example'
            FROM (SELECT i, {sorted(LANES)}[1 + {pick(5, len(LANES))}] AS lane, 15 + {pick(6, 6000)} / 100 AS base FROM range({self.a_day}) t(i))""")
        paid = con.execute("""SELECT SUM(ROUND((s.base_price - COALESCE(s.discount, 0)) * (1 + f.surcharge_pct / 100), 2)) FROM raw_shipments s JOIN raw_fuel f ON f.lane = s.lane
            WHERE s.status <> 'CANCELLED' AND CAST(s.created_at AS DATE) = ?""", [day]).fetchone()[0]
        self._settle(day, float(paid))
        return self.a_day

    def a_busy_day(self) -> int:
        """Colleagues edit a quarter of the other models, harmlessly. Returns how many commits that made."""
        names = [f"plan_{i:03}" for i in range(0, self.others, 4)]
        for k, name in enumerate(names):
            self.edit(f"Say who owns {name}", f"models/{name}.sql", "for the planning team", "for the planning team. Owner: network planning.", self.moment(9 + k // 60, k % 60))
        return len(names)


def measure(work: Path, a_day: int, others: int) -> dict:
    folder = work / f"{a_day}_{others}"
    company = Company(folder / "company", a_day, others)
    company.create(7)
    edited = company.a_busy_day()
    company.spoil("discount")
    company.night()
    mistake = company.git("log", "--format=%h", "-n", "1", "--abbrev=10", f"--grep={EDITS['discount'][0]}").strip()
    took, answers = [], set()
    for n in range(TIMES):
        started = time.perf_counter()
        evidence, _, _ = check(company.folder, folder / f"evidence_{n}")
        read = time.perf_counter()
        package, _, _ = run_secant(load_bundle(evidence))
        took.append((read - started, time.perf_counter() - read))
        answers.add((package.court["root"], package.diagnosis.confidence_band.value))
    if len(answers) > 1:
        raise ValueError(f"the same day got different answers: {sorted(answers)}")
    reading, investigating = (dict(middle=round(statistics.median(t), 2), slowest=round(max(t), 2)) for t in zip(*took, strict=True))
    with duckdb.connect(str(evidence / "snapshot.duckdb"), read_only=True) as con:
        rows = con.execute("SELECT COUNT(*) FROM raw_shipments").fetchone()[0]
    return dict(shipments_a_day=a_day, rows_copied=rows, models=len(company.models), edited_that_day=edited + 1, suspects=len(package.court["suspects"]), replays=package.court["usage"]["replays"],
                read_seconds=reading, investigate_seconds=investigating, right=package.court["root"] == f"change:{mistake}", band=package.diagnosis.confidence_band.value)


def _remove(folder: Path) -> None:
    """Git marks its objects read-only, which Windows takes literally."""
    for path in folder.rglob("*") if folder.exists() else ():
        path.chmod(0o700)
    shutil.rmtree(folder, ignore_errors=True)


def run(work: Path, sizes: list[tuple[int, int]]) -> list[dict]:
    duckdb.connect().execute("SELECT ?", [1])  # its Python client loads pandas, if there is one, at the first parameter: not Secant's time
    out = []
    for a_day, others in sizes:
        _remove(work / f"{a_day}_{others}")
        out.append(measure(work, a_day, others))
        _remove(work / f"{a_day}_{others}")
        print(json.dumps(out[-1]), flush=True)
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", type=Path, default=Path("runs/scale"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--quick", action="store_true", help="only the first two sizes")
    a = ap.parse_args(argv)
    rows = run(a.work, SIZES[:2] if a.quick else SIZES)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(dict(seed=7, times=TIMES, rows=rows), indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
