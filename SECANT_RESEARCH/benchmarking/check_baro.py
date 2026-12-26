"""Is our copy of BARO the authors' BARO? Runs their published steps with pandas and scikit-learn and compares the rankings.

Steps taken from main.py, RCAEval/io/time_series.py and RCAEval/e2e/baro.py of https://github.com/phamquiluan/RCAEval (MIT), read at the
commit named in metadata/repositories_inspected.json.

python SECANT_RESEARCH/benchmarking/check_baro.py"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.preprocessing import RobustScaler

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "raw_datasets/benchmarks/rcaeval_hf"
HALF = 20 * 60 // 2


def published(folder: Path) -> list[str]:
    injected = int((folder / "inject_time.txt").read_text().split()[0])
    d = pd.read_parquet(folder / "metrics.parquet").drop(columns=["time.1"], errors="ignore")
    d = d.loc[:, ~d.columns.str.endswith("_latency-50")].replace([np.inf, -np.inf], np.nan).ffill().fillna(0)
    memory = [c for c in d.columns if c.endswith("_mem")]
    d[memory] = d[memory] / 1e6
    before, after = d[d.time < injected].tail(HALF).drop(columns="time"), d[d.time >= injected].head(HALF).drop(columns="time")
    before, after = (x.loc[:, (x != x.iloc[0]).any()] for x in (before, after))
    shared = [c for c in before.columns if c in after.columns]
    score = RobustScaler().fit(before[shared].to_numpy()).transform(after[shared].to_numpy()).max(axis=0)
    return list(dict.fromkeys(shared[i].split("_")[0] for i in np.argsort(-score, kind="stable")))


def compare(folder: Path) -> dict:
    sys.path.insert(0, str(ROOT.parent))
    from bench.rcaeval import as_published, load
    from secant_court.telemetry import baro
    readings, since = load(folder)
    suite, service, fault, _ = folder.name.split("_")
    theirs, ours = published(folder), baro(as_published(readings, since), since)
    merged = list(dict.fromkeys(n.replace("-db", "") for n in theirs))
    place = lambda names, s: names.index(s) + 1 if s in names else 99
    return dict(suite=suite, fault=fault, theirs=place(theirs, service), ours=place(ours, service), with_databases_merged=place(merged, service.replace("-db", "")), same_first=theirs[:1] == ours[:1], first=theirs[0])


def main() -> None:
    with ProcessPoolExecutor(8) as pool:
        rows = list(pool.map(compare, sorted(p for p in DATA.iterdir() if (p / "metrics.parquet").exists()), chunksize=4))
    groups = defaultdict(list)
    for r in rows:
        for g in ("all", r["suite"]):
            groups[g].append(r)
    out = {g: dict(cases=len(v), same_first=sum(r["same_first"] for r in v), **{who: [round(sum(r[who] <= k for r in v) / len(v), 3) for k in (1, 3, 5)] for who in ("theirs", "ours", "with_databases_merged")}) for g, v in groups.items()}
    (ROOT / "reports/baro_check.json").write_text(json.dumps(dict(top="1, 3, 5", groups=out, rows=rows), indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
