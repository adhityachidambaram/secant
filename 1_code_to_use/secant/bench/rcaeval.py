"""An outside check of the telemetry evidence: RCAEval (Pham et al., WWW 2025), failures injected into three microservice systems.

Data: https://zenodo.org/records/14590730 (CC BY 4.0). It is not part of this repository. Unpack an archive, for example RE1-OB.zip (31 MB), then

  python -m bench.rcaeval --data path/to/RE1-OB --out docs/results/rcaeval_re1_ob.json

Only secant_court/telemetry.py is used here: these failures have no queries, no ledger and no change history, so nothing can be undone on a
copy. Its rule was developed on RE1-OB, RE1-SS and RE1-TT, and on no other archive of the record. So the result also says how many failures
are named with every other setting of its limits, and with the limits chosen without the service that is being tested. The files whose names end
in first_look hold what a frozen rule named in an archive it had never seen: the rule before this one, developed on RE1-OB alone, in RE1-SS and
RE1-TT, and this one in RE2-SS.

AC@k is the share of failures whose faulty service is among the first k names; Avg@5 is the mean of AC@1 to AC@5, as in the paper. BARO gets
its data prepared as in its authors' own code (main.py and e2e/baro.py of RCAEval), and with it the Avg@5 they list for RE1-SS and RE1-TT."""
from __future__ import annotations

import argparse
import json
import re
from bisect import bisect_left
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import exp, log
from pathlib import Path

import duckdb

from bench.stats import cluster_bootstrap, mcnemar, wilson
from bench.suite import WORKERS
from secant_court import telemetry
from secant_court.court import run_info
from secant_court.telemetry import Telemetry, baro, rank, seconds

_FILES = ("simple_data.csv", "simple_metrics.csv", "data.csv", "metrics.csv", "metrics.parquet", "metrics.json")
_CASE = re.compile(r"(?:^|_)(?P<service>[a-z][a-z\-]*)_(?P<fault>cpu|mem|disk|socket|delay|loss|f\d)_(?P<run>\d+)$", re.I)
_TIME_AGAIN = re.compile(r"time_\d+")  # DuckDB's name for a second column called time
METHODS = ("chance", "baro", "secant")
WINDOW = 600  # readings before and after the injection that RCAEval keeps by default
LIMITS = ("CLEAR_RISE", "OWN_SHARE", "SMALL")
SETTINGS = list(product([log(r) for r in (1.2, 1.25, 1.3, 4 / 3, 1.4, 1.5, 1.75, 2.0)], (0.25, 0.5, 0.75), (0.01, 0.02, 0.05, 0.1, 0.2)))


def cases(root: Path) -> list[tuple[Path, str, str]]:
    """(folder, faulty service, fault). The name is one folder or several: RE1/online-boutique/adservice_cpu/1 or re1ob_adservice_cpu_1."""
    found = []
    for file in sorted(root.rglob("inject_time.txt")):
        if (m := _CASE.search("_".join(file.parent.relative_to(root.parent).parts))) and any((file.parent / f).exists() for f in _FILES):
            found.append((file.parent, m["service"].lower(), m["fault"].lower()))
    return found


def load(folder: Path) -> tuple[Telemetry, float]:
    file = next(folder / f for f in _FILES if (folder / f).exists())
    since = seconds((folder / "inject_time.txt").read_text(encoding="utf-8").split()[0])
    if file.suffix == ".json" and isinstance(raw := json.loads(file.read_text(encoding="utf-8")), dict):
        times = sorted({float(t) for points in raw.values() for t, _ in points})
        at = {t: i for i, t in enumerate(times)}
        series: dict[str, list[float | None]] = {name: [None] * len(times) for name in raw}
        for name, points in raw.items():
            for t, v in points:
                series[name][at[float(t)]] = None if v is None else float(v)
        return Telemetry(times, series), since
    reader = dict(csv="read_csv", parquet="read_parquet", json="read_json")[file.suffix[1:]]
    with duckdb.connect() as con:
        found = con.execute(f"SELECT * FROM {reader}(?) WHERE time IS NOT NULL ORDER BY time", [str(file)])
        names, columns = [d[0] for d in found.description], list(zip(*found.fetchall()))
    clean = lambda values: [None if v is None or v != v else float(v) for v in values]
    return Telemetry([float(t) for t in columns[names.index("time")]], {n: clean(c) for n, c in zip(names, columns) if "_" in n and not _TIME_AGAIN.fullmatch(n) and all(isinstance(v, (int, float, type(None))) for v in c)}), since


def as_published(t: Telemetry, since: float) -> Telemetry:
    """What BARO's authors feed it: no median latencies, gaps filled with the last reading or 0, memory in megabytes, ten minutes on either side,
    and only columns that vary both before and after. The unit counts, because a reading whose quartiles are equal is scored by its bare rise.
    Twelve decimals are kept: like scikit-learn, which they use, this takes no rounding error for a spread."""
    cut, series = bisect_left(t.times, since), {}
    first, last = max(cut - WINDOW, 0), cut + WINDOW
    for name, values in t.series.items():
        if name.endswith("_latency-50"):
            continue
        filled, held = [], None
        for v in values:
            held = v if v is not None else held
            filled.append(0.0 if held is None else held)
        if len({*filled[first:cut]}) > 1 and len({*filled[cut:last]}) > 1:
            unit = 1e6 if name.endswith("_mem") else 1.0
            series[name] = [round(v / unit, 12) for v in filled[first:last]]
    return Telemetry(t.times[first:last], series)


def _judge(case: tuple[Path, str, str]) -> dict:
    folder, service, fault = case
    readings, since = load(folder)
    ranked = dict(baro=baro(as_published(readings, since), since), secant=[r.node for r in rank(readings, since)])
    return dict(case="/".join(folder.parts[-3:]), service=service, fault=fault, nodes=len(ranked["secant"]),
                place={m: names.index(service) + 1 if service in names else None for m, names in ranked.items()})


def _tried(case: tuple[Path, str, str]) -> list[bool]:
    """Is the faulty service named first? One answer for every setting of the limits."""
    found, kept, hits = telemetry.levels(*load(case[0])), [getattr(telemetry, name) for name in LIMITS], []
    for setting in (*SETTINGS, kept):
        for name, value in zip(LIMITS, setting):
            setattr(telemetry, name, value)
        hits.append(telemetry.order_by_rule(found)[0].node == case[1])
    return hits[:-1]


def _held_out(found: list[tuple[Path, str, str]], hits: list[list[bool]]) -> dict:
    """The limits that name most failures of the other services, tried on the service left out. Where several settings are equally good, their average."""
    named = {}
    for service in sorted({c[1] for c in found}):
        count = lambda i, mine: sum(h[i] for c, h in zip(found, hits) if (c[1] == service) == mine)
        others = [count(i, False) for i in range(len(SETTINGS))]
        best = [i for i, n in enumerate(others) if n == max(others)]
        named[service] = round(sum(count(i, True) for i in best) / len(best), 2)
    return dict(named=round(sum(named.values()), 1), by_service=named)


def _by_setting(rows: list[dict], method: str) -> tuple[float, float]:
    """The same fault in the same service was injected several times. Those runs are alike, so whole settings are resampled."""
    return cluster_bootstrap(rows, lambda r: f"{r['service']}/{r['fault']}", lambda found: sum(r["place"][method] == 1 for r in found) / len(found))


def _scores(rows: list[dict], method: str) -> dict:
    n = len(rows)
    if method == "chance":
        at = [sum(min(k / r["nodes"], 1) for r in rows if r["nodes"]) / n for k in range(1, 6)]
        return dict(ac1=round(at[0], 3), ac3=round(at[2], 3), avg5=round(sum(at) / 5, 3))
    hits = [sum(1 for r in rows if (r["place"][method] or 99) <= k) for k in range(1, 6)]
    return dict(ac1=round(hits[0] / n, 3), ac1_95=[round(x, 3) for x in wilson(hits[0], n)], ac1_95_by_setting=[round(x, 3) for x in _by_setting(rows, method)], ac3=round(hits[2] / n, 3), avg5=round(sum(hits) / 5 / n, 3))


def run(root: Path) -> dict:
    found = cases(root)
    if not found:
        raise SystemExit(f"no failure case found under {root}: a case is a folder like <service>_<fault>/<run> with inject_time.txt and a metrics file")
    with ProcessPoolExecutor(WORKERS) as pool:
        rows, hits = list(pool.map(_judge, found, chunksize=2)), list(pool.map(_tried, found, chunksize=2))
    first = {m: [r["place"][m] == 1 for r in rows] for m in ("baro", "secant")}
    only = [sum(a and not b for a, b in zip(first[x], first[y])) for x, y in (("baro", "secant"), ("secant", "baro"))]
    return dict(data=root.name, engine=run_info(False), cases=len(rows), scores={f: {m: _scores([r for r in rows if f in ("all", r["fault"])], m) for m in METHODS} for f in ["all", *sorted({r["fault"] for r in rows})]},
                first_place=dict(only_baro=only[0], only_secant=only[1], p_exact_mcnemar=round(mcnemar(*only), 6)),
                thresholds=dict(tried=[dict(clear_rise=round(exp(clear), 3), own_share=share, small=small, named=sum(h[i] for h in hits)) for i, (clear, share, small) in enumerate(SETTINGS)], chosen_without_the_service=_held_out(found, hits)), rows=rows)


def table(result: dict) -> str:
    lines = ["| Fault | Method | AC@1 | AC@3 | Avg@5 |", "|---|---|---|---|---|"]
    return "\n".join(lines + [f"| {fault} | {m} | {s['ac1']} | {s['ac3']} | {s['avg5']} |" for fault, by in result["scores"].items() for m, s in by.items()])


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    result = run(a.data.resolve())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")
    print(f"{result['cases']} failures from {result['data']}\n{table(result)}\n{json.dumps(result['first_place'])}\nThresholds chosen without the tested service: {json.dumps(result['thresholds']['chosen_without_the_service'])}")


if __name__ == "__main__":
    main()
