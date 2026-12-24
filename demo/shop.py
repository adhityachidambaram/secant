"""A small parcel company to watch: a Git repository of SQL models, a DuckDB warehouse, a nightly pipeline and a finance ledger.

It is the platform, not Secant. It writes to its own folder; Secant only reads it.

  python -m demo.shop new demo_shop                        twelve quiet nights
  python -m demo.shop break demo_shop --case discount      someone commits a mistake, or a supplier sends bad data (see CASES)
  python -m demo.shop night demo_shop                      the next nightly run
  python -m ingest check --project demo_shop --level 2     what Secant makes of it
  python -m demo.shop fix demo_shop                        the engineer reverts the bad commit and reruns the day

Break it yourself: edit any file in demo_shop/models, commit it with Git, and run the next night."""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import duckdb

FIRST_DAY, QUIET_NIGHTS, A_DAY = date(2026, 12, 9), 12, 420
LANES = {"north": 6.5, "south": 7.25, "east": 5.75, "west": 8.4, "air": 12.6}

MODELS = {
    "stg_shipments": """-- One row per billable shipment
SELECT
  s.shipment_id,
  CAST(s.created_at AS DATE) AS ship_day,
  s.customer_id,
  s.lane,
  s.base_price,
  COALESCE(s.discount, 0) AS discount
FROM raw_shipments s
WHERE s.status <> 'CANCELLED'
""",
    "shipment_charges": """-- What each shipment is billed
SELECT
  s.shipment_id,
  s.ship_day,
  s.lane,
  c.country,
  s.base_price - s.discount AS net_price,
  ROUND((s.base_price - s.discount) * (1 + f.surcharge_pct / 100.0), 2) AS charge
FROM stg_shipments s
JOIN raw_customers c ON c.customer_id = s.customer_id
JOIN raw_fuel f ON f.lane = s.lane
""",
    "daily_revenue": """-- The number on the revenue dashboard
SELECT
  ship_day,
  COUNT(*) AS shipments,
  ROUND(SUM(charge), 2) AS revenue
FROM shipment_charges
GROUP BY ship_day
""",
    "lane_revenue": """-- Revenue by lane, for the operations report
SELECT
  ship_day,
  lane,
  ROUND(SUM(charge), 2) AS revenue
FROM shipment_charges
GROUP BY ship_day, lane
""",
}

PROJECT = """name: parcel-shop
report:
  job: revenue_dashboard
  reads: daily_revenue
  value: revenue
  deadline: "08:00"
  due_days_later: 1
warehouse: warehouse.duckdb
models: models
loaders:
  load_shipments: [raw_shipments]
  load_reference: [raw_customers, raw_fuel]
files:
  config/dashboard.yaml: [revenue_dashboard]
  config/pipeline.yaml: [load_shipments, load_reference]
runs: state/runs.jsonl
logs: [state/pipeline.log]
ledger: state/ledger.csv
utc_offset: "+05:30"
"""

HARMLESS = [
    ("Pipeline logs one line per step", "config/pipeline.yaml", "log_level: WARN", "log_level: INFO"),
    ("Explain the lane column", "models/lane_revenue.sql", "-- Revenue by lane, for the operations report", "-- Revenue by lane, for the operations report. A lane is a pickup region."),
    ("Dashboard cache ttl 300 to 600", "config/dashboard.yaml", "cache_ttl: 300", "cache_ttl: 600"),
    ("Note who owns the charges model", "models/shipment_charges.sql", "-- What each shipment is billed", "-- What each shipment is billed. Owner: billing team."),
]

EDITS = {
    "discount": ("Simplify discount handling in staging", "stg_shipments", "COALESCE(s.discount, 0) AS discount", "s.discount"),
    "cancelled": ("Keep every shipment state in staging", "stg_shipments", "\nWHERE s.status <> 'CANCELLED'", ""),
    "fuel": ("Read the fuel surcharge as a fraction", "shipment_charges", "f.surcharge_pct / 100.0", "f.surcharge_pct / 1000.0"),
    "crash": ("Read the price from the new contract column", "shipment_charges", "s.base_price - s.discount AS net_price", "s.contract_price - s.discount AS net_price"),
    "renamed": ("Rename lane to route in staging", "stg_shipments", "  s.lane,\n", "  s.lane AS route,\n"),
    "peak": ("Peak season surcharge of 3 percent from today, agreed with finance", "shipment_charges", "/ 100.0), 2) AS charge", "/ 100.0) * 1.03, 2) AS charge"),
}
CASES = {
    "discount": "a commit loses the revenue of every shipment without a discount",
    "cancelled": "a commit bills cancelled shipments",
    "fuel": "a commit makes the fuel surcharge ten times too small",
    "crash": "a commit reads a column that does not exist, so the step fails and there is no report",
    "renamed": "a commit renames a column that a later step still reads: every step finishes, and the report has no number",
    "duplicates": "the carrier sends part of its file twice; nobody changed anything",
    "cents": "the air lane arrives in cents instead of whole units; nobody changed anything",
    "peak": "a legitimate price change: finance applies it too, so nothing is wrong",
    "two": "the lost discount and the duplicate file on the same day",
    "peak_and_discount": "the legitimate price change hides part of the lost discount",
}


class Shop:
    models, a_day = MODELS, A_DAY

    def __init__(self, folder: str | Path) -> None:
        self.folder, self.state = Path(folder).resolve(), Path(folder).resolve() / "state"

    # Git -----------------------------------------------------------------------
    def git(self, *args: str, at: datetime | None = None) -> str:
        env = {**os.environ, "GIT_AUTHOR_NAME": "Shop Engineer", "GIT_AUTHOR_EMAIL": "engineer@shop.example", "GIT_COMMITTER_NAME": "Shop Engineer",
               "GIT_COMMITTER_EMAIL": "engineer@shop.example", "GIT_TERMINAL_PROMPT": "0"}
        if at:
            env |= {"GIT_AUTHOR_DATE": f"{at.isoformat()}+05:30", "GIT_COMMITTER_DATE": f"{at.isoformat()}+05:30"}
        done = subprocess.run(["git", "-C", str(self.folder), "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false", *args], capture_output=True, text=True, encoding="utf-8", env=env)
        if done.returncode:
            raise SystemExit(f"git {args[0]} failed: {done.stderr.strip() or done.stdout.strip()}")
        return done.stdout

    def write(self, path: str, text: str) -> None:
        file = self.folder / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8", newline="\n")

    def edit(self, summary: str, path: str, old: str, new: str, at: datetime) -> bool:
        text = (self.folder / path).read_text(encoding="utf-8").replace("\r\n", "\n")
        if old not in text:
            return False
        self.write(path, text.replace(old, new, 1))
        self.git("add", path)
        self.git("commit", "-q", "-m", summary, at=at)
        return True

    # the calendar ----------------------------------------------------------------
    @property
    def plan(self) -> dict:
        file = self.state / "plan.json"
        return json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}

    def save(self, **changes) -> None:
        (self.state / "plan.json").write_text(json.dumps({**self.plan, **changes}, indent=1), encoding="utf-8")

    @property
    def today(self) -> date:
        """The business day that has not been processed yet."""
        return date.fromisoformat(self.plan["next_day"])

    # a new company ------------------------------------------------------------------
    def create(self, seed: int) -> None:
        if self.folder.exists() and any(self.folder.iterdir()):
            raise SystemExit(f"{self.folder} is not empty")
        self.state.mkdir(parents=True)
        self.git("init", "-q", "-b", "main")
        for name, sql in self.models.items():
            self.write(f"models/{name}.sql", sql)
        self.write("secant.yaml", PROJECT)
        self.write("config/dashboard.yaml", "title: Revenue\ncache_ttl: 300\n")
        self.write("config/pipeline.yaml", "retries: 2\nlog_level: WARN\n")
        self.write(".gitignore", "warehouse.duckdb*\nstate/\n")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "Nightly revenue pipeline", at=datetime.combine(FIRST_DAY - timedelta(days=1), datetime.min.time()) + timedelta(hours=15))
        self.save(seed=seed, next_day=str(FIRST_DAY), notes=0)
        with self.warehouse() as con:
            con.execute("CREATE TABLE raw_shipments (shipment_id TEXT, created_at TIMESTAMP, customer_id INTEGER, lane TEXT, base_price DECIMAL(10,2), discount DECIMAL(10,2), status TEXT, contact_email TEXT)")
            con.execute("CREATE TABLE raw_customers (customer_id INTEGER, name TEXT, country TEXT)")
            con.execute("CREATE TABLE raw_fuel (lane TEXT, surcharge_pct DOUBLE)")
            self.fill(con, "raw_customers", [(i, f"Customer {i}", random.Random(seed + i).choice(["IN", "SG", "AE", "GB"])) for i in range(1, 151)])
            self.fill(con, "raw_fuel", list(LANES.items()))
        for i in range(QUIET_NIGHTS):
            if i % 5 == 3:
                self.harmless()
            self.night()

    def warehouse(self) -> duckdb.DuckDBPyConnection:
        return duckdb.connect(str(self.folder / "warehouse.duckdb"))

    @staticmethod
    def fill(con: duckdb.DuckDBPyConnection, table: str, rows: list) -> None:
        con.execute(f"INSERT INTO {table} VALUES " + ", ".join([f"({', '.join('?' * len(rows[0]))})"] * len(rows)), [v for r in rows for v in r])

    def moment(self, hour: int, minute: int = 0) -> datetime:
        return datetime(self.today.year, self.today.month, self.today.day, hour, minute)

    def harmless(self, hour: int = 11) -> None:
        turn = self.plan["notes"]
        if turn < len(HARMLESS):
            self.edit(*HARMLESS[turn], at=self.moment(hour, 10 + turn))
        self.save(notes=turn + 1)

    # what goes wrong --------------------------------------------------------------------
    def spoil(self, case: str) -> str:
        """Everything that happens on the current business day, before the nightly run."""
        self.harmless(10)
        for i, name in enumerate({"two": ["discount"], "peak_and_discount": ["peak", "discount"]}.get(case, [case] if case in EDITS else [])):
            summary, model, old, new = EDITS[name]
            if not self.edit(summary, f"models/{model}.sql", old, new, self.moment(14 + i, 20)):
                raise SystemExit(f"models/{model}.sql no longer holds the text this case replaces; edit the file by hand instead")
        if case in ("peak", "peak_and_discount"):
            self.save(peak_from=str(self.today))
        if case in ("duplicates", "two", "cents"):
            self.save(bad_file={"two": "duplicates"}.get(case, case))
        return CASES[case]

    def fix(self) -> str:
        """The engineer's own work after a person approved the plan: take the bad commit back, get a clean file, run the day again."""
        day = date.fromisoformat(self.plan["next_day"]) - timedelta(days=1)
        mistakes = {EDITS[name][0] for name in EDITS if name != "peak"}
        for commit, summary in (line.split("\t", 1) for line in self.git("log", "--format=%H%x09%s", f"--since={day}T00:00:00+05:30").splitlines()):
            if summary in mistakes:
                self.git("revert", "--no-edit", commit, at=datetime.combine(day + timedelta(days=1), datetime.min.time()) + timedelta(hours=10))
        self.save(next_day=str(day))
        return self.night(hour=11)

    # the nightly pipeline -----------------------------------------------------------------
    def night(self, hour: int = 1) -> str:
        """Process the current business day, the way a scheduler would after midnight."""
        day, clock = self.today, datetime.combine(self.today + timedelta(days=1), datetime.min.time()) + timedelta(hours=hour)
        runs, lines, broken = [], [], set()
        with self.warehouse() as con:
            for job, wants, work in self._steps(con, day):
                start, clock = clock, clock + timedelta(minutes=4)
                if broken & set(wants):
                    status, error = "SKIPPED", "a step before it failed"
                    broken.add(job)
                else:
                    try:
                        status, error, rows = "SUCCESS", "", work()
                        lines.append((clock, "INFO", job, f"{rows} rows for {day}"))
                    except duckdb.Error as exc:
                        status, error = "FAILED", str(exc).strip().splitlines()[0]
                        lines.append((clock, "ERROR", job, error))
                        broken.add(job)
                runs.append(dict(job=job, day=str(day), status=status, start=start.isoformat(), end=clock.isoformat(), error=error))
        with (self.state / "runs.jsonl").open("a", encoding="utf-8") as f:
            f.writelines(json.dumps(r) + "\n" for r in runs)
        with (self.state / "pipeline.log").open("a", encoding="utf-8") as f:
            f.writelines(f"{ts.isoformat()} {level} {job}: {msg}\n" for ts, level, job, msg in lines)
        self.save(next_day=str(day + timedelta(days=1)), bad_file=None)
        return str(day)

    def _steps(self, con: duckdb.DuckDBPyConnection, day: date):
        yield "load_reference", [], lambda: con.execute("SELECT COUNT(*) FROM raw_customers").fetchone()[0]
        yield "load_shipments", [], lambda: self._load(con, day)
        models = {Path(p).stem: self.git("show", f"HEAD:{p}") for p in self.git("ls-tree", "-r", "--name-only", "HEAD", "models/").split() if p.endswith(".sql")}
        reads = {m: [t for t in re.findall(r"\b(?:from|join)\s+(\w+)", re.sub(r"--.*", "", sql), re.I)] for m, sql in models.items()}
        done: list[str] = []
        while left := [m for m in models if m not in done]:
            ready = next((m for m in left if not set(reads[m]) & set(left) - {m}), left[0])
            done.append(ready)
            yield ready, ["load_shipments", *reads[ready]], lambda m=ready: self._build(con, m, models[m], day)

    @staticmethod
    def _build(con: duckdb.DuckDBPyConnection, model: str, sql: str, day: date) -> int:
        """Only the day's rows are rebuilt, so what was published on earlier days stays as it was."""
        con.execute(f"CREATE OR REPLACE TEMP TABLE fresh AS SELECT * FROM ({sql.strip().rstrip(';')}\n) q WHERE q.ship_day = DATE '{day}'")
        con.execute(f'CREATE TABLE IF NOT EXISTS "{model}" AS SELECT * FROM fresh LIMIT 0')
        have = {r[0] for r in con.execute(f'DESCRIBE "{model}"').fetchall()}
        for name, kind in [(r[0], r[1]) for r in con.execute("DESCRIBE fresh").fetchall()]:
            if name not in have:
                con.execute(f'ALTER TABLE "{model}" ADD COLUMN "{name}" {kind}')
        con.execute(f"DELETE FROM \"{model}\" WHERE ship_day = DATE '{day}'")
        con.execute(f'INSERT INTO "{model}" BY NAME SELECT * FROM fresh')
        return con.execute("SELECT COUNT(*) FROM fresh").fetchone()[0]

    def _load(self, con: duckdb.DuckDBPyConnection, day: date) -> int:
        """The carrier's file of the day, and what finance was paid for it. Finance never looks at the warehouse."""
        rng, plan = random.Random(f"{self.plan['seed']}-{day}"), self.plan
        busy = 0.8 if day.weekday() == 6 else 1.0
        rows, paid = [], 0.0
        for i in range(int(self.a_day * busy * rng.uniform(0.96, 1.04))):
            lane, base = rng.choice(list(LANES)), round(rng.lognormvariate(3.6, 0.35), 2)
            discount, status = round(base * 0.1, 2) if rng.random() < 0.7 else None, "CANCELLED" if rng.random() < 0.04 else "DELIVERED"
            customer = rng.randint(1, 150)
            rows.append([f"S{day:%m%d}-{i:04}", datetime(day.year, day.month, day.day, rng.randint(6, 21), rng.randint(0, 59)), customer, lane, base, discount, status, f"customer{customer}@mail.example"])
            if status != "CANCELLED":
                peak = 1.03 if plan.get("peak_from") and str(day) >= plan["peak_from"] else 1.0
                paid += round((base - (discount or 0)) * (1 + LANES[lane] / 100) * peak, 2)
        if plan.get("bad_file") == "duplicates":
            rows += [list(r) for r in rng.sample(rows, len(rows) // 8)]
        if plan.get("bad_file") == "cents":
            for r in rows:
                if r[3] == "air":
                    r[4], r[5] = r[4] * 100, r[5] and r[5] * 100
        con.execute("DELETE FROM raw_shipments WHERE CAST(created_at AS DATE) = ?", [day])
        self.fill(con, "raw_shipments", rows)
        self._settle(day, paid)
        return len(rows)

    def _settle(self, day: date, paid: float) -> None:
        settled = round(paid * (1 + random.Random(f"ledger-{self.plan['seed']}-{day}").uniform(-0.0002, 0.0002)), 2)
        file = self.state / "ledger.csv"
        ledger = dict(csv.reader(file.read_text(encoding="utf-8").splitlines()[1:])) if file.exists() else {}
        ledger[str(day)] = str(settled)
        file.write_text("day,value\n" + "".join(f"{d},{v}\n" for d, v in ledger.items()), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m demo.shop", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["new", "break", "night", "fix"])
    ap.add_argument("folder")
    ap.add_argument("--case", choices=sorted(CASES), default="discount")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args(argv)
    shop = Shop(a.folder)
    if a.command == "new":
        shop.create(a.seed)
        print(f"{shop.folder}: {QUIET_NIGHTS} quiet nights, the next business day is {shop.today}")
    elif a.command == "break":
        print(f"{shop.today}: {shop.spoil(a.case)}")
    elif a.command == "night":
        print(f"processed {shop.night()}")
    else:
        print(f"reverted and processed again: {shop.fix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
