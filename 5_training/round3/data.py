"""Reads every set of outages into one form, and keeps it, so that thinning and training start from the same thing.

An outage: times and series (readings), lines (time, service, level, message, count), spans, since (start of the trouble), right (services at fault,
empty where nothing is wrong), group (everything that must stay on one side together), and what it is."""
from __future__ import annotations

import csv
import json
import pickle
import re
import sys
from bisect import bisect_left
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
REPO = HOME / "repo"
sys.path[:0] = [str(REPO), str(REPO / "SECANT_RESEARCH/benchmarking")]
from secant_court.paths import Span, span  # noqa: E402
from secant_court.telemetry import Telemetry, read  # noqa: E402
from split import side  # noqa: E402
from split2 import side2  # noqa: E402

DATA, CACHE = Path.home() / "data", Path.home() / "data/cache"
WINDOW, MOST_TRACES = 600, 1500
csv.field_size_limit(1 << 26)


@dataclass
class Outage:
    name: str
    source: str
    kind: str
    group: str
    side: str
    since: float
    right: list[str]
    times: list[float]
    series: dict[str, list]
    lines: list[tuple]
    spans: list[Span]
    services: list[str]
    note: dict = field(default_factory=dict)


def recording(folder: Path, source: str, system: str = "") -> Outage | None:
    truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
    if source == "kit" and "expect" in truth:
        right = list(truth["expect"].get("services") or [])
        if not right and truth["expect"].get("also_ok_services"):
            return None  # a harmless restart: naming it is neither right nor wrong
    else:
        right = [n for n in (truth.get("node"), *truth.get("also", [])) if n]
    since, stop = truth["fault_on"], truth["fault_off"]
    t = read(folder / "telemetry.csv")
    n = sum(x < stop for x in t.times)
    lines = [(r["time"], r["service"], r["level"], r["message"], r["count"]) for r in map(json.loads, (folder / "logs.jsonl").read_text(encoding="utf-8").splitlines()) if r["time"] < stop]
    spans = [s for x in (folder / "traces.jsonl").read_text(encoding="utf-8").splitlines() if (s := span(json.loads(x))) and s.start < stop]
    kind, seed = truth.get("scenario") or truth["kind"], int(truth.get("seed", 0))
    name = folder.name if not system else f"{system}/{folder.name}"
    group = f"teastore {'quiet ' + name if not right else kind + ' ' + right[0]}" if source == "teastore" else f"{source} {name}"
    return Outage(name, source, kind, group, side2(source) if source in ("teastore", "oldfinal", "practice2") else side(source, kind, seed, system), since, right, t.times[:n], {k: v[:n] for k, v in t.series.items()}, lines, spans,
                  truth["system"]["names"], dict(seed=seed, calls=truth["system"].get("calls", {}), both=bool(truth.get("expect", {}).get("both"))))


def rcaeval(folder: Path) -> Outage | None:
    import duckdb
    from bench.rcaeval import load
    part = folder.parent.parent.name  # RE1-OB
    m = re.fullmatch(r"(.+)_(cpu|mem|disk|socket|delay|loss|f\d)", folder.parent.name)
    if not m:
        return None
    service, fault = m[1], m[2]
    t, since = load(folder)
    a, b = bisect_left(t.times, since - WINDOW), bisect_left(t.times, since + WINDOW)
    t = Telemetry(t.times[a:b], {k: v[a:b] for k, v in t.series.items() if any(x is not None for x in v[a:b])})
    lines, spans = [], []
    with duckdb.connect() as con:
        con.execute("SET threads = 1")
        if (f := folder / "logs.csv").exists():
            try:
                found = con.execute(r"""SELECT floor(ts / 5) * 5, container_name, text, count(*)::INT FROM (SELECT try_cast(timestamp AS DOUBLE) / 1e9 AS ts, container_name,
                    regexp_replace(left(message::VARCHAR, 400), '\d+\.\d+|\d{4,}', '0', 'g') AS text FROM read_csv(?, all_varchar = true, ignore_errors = true, max_line_size = 20000000) WHERE message IS NOT NULL)
                    WHERE ts BETWEEN ? AND ? GROUP BY ALL ORDER BY 1""", [str(f), since - WINDOW, since + WINDOW]).fetchall()
                # a shape seen thousands of times is kept once for each five seconds, with its count
                lines = [(x, s or "", "", text, n) for x, s, text, n in found]
            except duckdb.Error as why:
                print("logs", folder, str(why)[:100])
        if (f := folder / "traces.csv").exists():
            try:
                src = "read_csv(?, all_varchar = true, ignore_errors = true)"
                found = con.execute(f"""WITH s AS (SELECT traceID, serviceName, try_cast(startTime AS DOUBLE) / 1e6 AS began, try_cast(duration AS DOUBLE) / 1e6 AS took, coalesce(try_cast(statusCode AS DOUBLE), 0)::INT AS code,
                    spanID, coalesce(parentSpanID, '') AS parent FROM {src}), w AS (SELECT traceID, min(began) AS opened FROM s GROUP BY 1 HAVING opened BETWEEN ? AND ?),
                    k AS (SELECT traceID FROM (SELECT traceID, row_number() OVER (PARTITION BY opened >= ? ORDER BY hash(traceID)) AS n FROM w) WHERE n <= ?)
                    SELECT s.* FROM s JOIN k USING (traceID) WHERE took IS NOT NULL""", [str(f), since - WINDOW, since + WINDOW, since, MOST_TRACES // 2]).fetchall()
                spans = [Span(*r) for r in found]
            except duckdb.Error as why:
                print("traces", folder, str(why)[:100])
    system = part.split("-")[1].lower()
    names = sorted({c.rpartition("_")[0] for c in t.series})
    return Outage(f"{part}/{folder.parent.name}/{folder.name}", "rcaeval", fault, f"rcaeval {part} {service} {fault}", side("rcaeval", fault, 0, system), since, [service],
                  t.times, t.series, lines, spans, names, dict(part=part, system=system))


def _one(job: tuple) -> tuple[str, str]:
    how, folder, *rest = job
    out = CACHE / (re.sub(r"[^\w.-]+", "_", "_".join([how, *rest, *folder.parts[-3:]])) + ".pkl")
    if not out.exists():
        o = recording(folder, how, *rest) if how in ("drawn", "kit", "teastore", "oldfinal", "practice2") else rcaeval(folder)
        if o is None:
            return str(folder), "left out"
        out.write_bytes(pickle.dumps(o, 5))
    return str(folder), "ok"


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    root = REPO / "SECANT_RESEARCH"
    what, jobs = sys.argv[1], []
    if what == "own":
        jobs += [("drawn", f) for f in sorted((root / "reconstructed_incidents/systems").iterdir()) if (f / "truth.json").exists()]
        for r in ("round0", "round1", "round2", "round3", "round3b", "round4", "round5"):
            base = root / "breaking_kit" / ("" if r == "round0" else r)
            jobs += [("kit", f, r) for part in ("recordings", "base") for f in sorted((base / part).iterdir()) if (f / "truth.json").exists()]
    elif what == "round2":
        for source, where in (("teastore", "final/teastore"), ("oldfinal", "final/live"), ("practice2", "practice2")):
            jobs += [(source, f) for f in sorted((DATA / where).iterdir()) if (f / "truth.json").exists()] if (DATA / where).exists() else []
    else:
        for part in sys.argv[2:]:
            jobs += [("rcaeval", f.parent) for f in sorted((DATA / "rcaeval" / part).rglob("inject_time.txt"))]
    with ProcessPoolExecutor(3) as pool:
        got = list(pool.map(_one, jobs, chunksize=2))
    print(len(jobs), "read", sum(x == "ok" for _, x in got), "left out", sum(x != "ok" for _, x in got))


if __name__ == "__main__":
    import data  # so that what is kept belongs to the module, not to this run
    data.main()
