"""Turns the Hotel Reservation runs (Zenodo 15589018, CC BY 4.0) into the recording form. For learning only. The record doesn't say when a fault starts; the visitors' failures and delays start 120 seconds
after the load in most runs, so every fault is taken to start there. Evidence runs from the load's start to three minutes into the fault. python hotel.py <raw> <out>"""
from __future__ import annotations

import csv
import json
import random
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data  # noqa: F401
from real2 import write
from secant_court.said import shape

WORDS = dict(dest_p50="latency-50", dest_p90="latency-90", dest_p95="latency-95", dest_qps="workload", cpu_usage="cpu", mem_usage="mem", net_receive="net-in", net_trainsmit="net-out", fs_write="disk-write", fs_read="disk-read", threads="threads")
short = lambda n: re.sub(r"-\d+$", "", n)
csv.field_size_limit(1 << 26)


def one(job: tuple[Path, Path, float | None]) -> str:
    run, out, middle = job
    fault = run.parent.name
    rows = list(csv.DictReader((run / "metric/metric.csv").open(encoding="utf-8")))
    at = [datetime.fromisoformat(r["timestamp"]).replace(tzinfo=timezone.utc).timestamp() for r in rows]
    # the load's own clock: its first line
    first = float(next(csv.DictReader((run / "_stats_history.csv").open(encoding="utf-8")))["Timestamp"])
    on = first + (middle or 120)
    stop, begin = on + 180, on - 120 if middle else first
    kept, table = -1e18, []
    names = sorted({k for r in rows[:5] for k in r if k and "&" in k and k.split("&")[1] in WORDS})
    head = ["time", *(f"{short(k.split('&')[0])}_{WORDS[k.split('&')[1]]}" for k in names), *(f"{short(k.split('&')[0])}_error" for k in names if k.endswith("&dest_qps"))]
    for t, r in zip(at, rows):
        if begin <= t < stop and t - kept >= 5:
            kept = t
            num = lambda k: float(r[k]) if r.get(k) not in (None, "", "NaN") else None
            table.append([t, *(num(k) for k in names), *((None if num(k) is None or num(k[:-3] + "success_rate") is None else round(num(k) * (1 - num(k[:-3] + "success_rate")), 5)) for k in names if k.endswith("&dest_qps"))])
    traces = json.loads((run / "trace/traces.json").read_text(encoding="utf-8"))
    r = random.Random(run.as_posix()[-30:])
    traces = [t for t in traces if begin <= min(s["startTime"] for s in t["spans"]) / 1e6 < stop]
    if len(traces) > 1500:
        traces = r.sample(traces, 1500)
    spans = []
    for t in traces:
        who = {k: short(p["serviceName"]) for k, p in t["processes"].items()}
        by = {s["spanID"]: s for s in t["spans"]}
        for s in t["spans"]:
            up = next((by[q["spanID"]] for q in s.get("references", []) if q["spanID"] in by), None)
            if up is not None and who[up["processID"]] == who[s["processID"]]:
                continue
            tags = {g["key"]: g["value"] for g in s.get("tags", [])}
            spans.append(dict(trace=t["traceID"], service=who[s["processID"]], start=s["startTime"] / 1e6, seconds=s["duration"] / 1e6, status=500 if str(tags.get("error", "")).lower() == "true" or str(tags.get("http.status_code", "")).startswith("5") else 200))
    lines = {}
    for f in (run / "log").glob("*-log.csv"):
        node = short(f.name.removesuffix("-log.csv"))
        for x in csv.DictReader(f.open(encoding="utf-8", errors="replace")):
            try:
                t = float(x["timestamp"]) / 1000 + 8 * 3600  # written eight hours behind the other clocks
            except (TypeError, ValueError):
                continue
            if begin <= t < stop and x["message"]:
                level = (re.search(r'"level":"(\w+)"', x["message"]) or [0, "info"])[1].upper()
                got = lines.setdefault((int(t // 5), node, level, shape(x["message"][:400])), [t, x["message"][:400], 0])
                got[2] += 1
    lines = sorted((dict(time=t, service=node, level=level, message=text, count=n) for (_, node, level, _), (t, text, n) in lines.items()), key=lambda x: x["time"])
    m = re.match(r"(.+)-0-(container-kill|network-delay|network-loss|pod-failure|pod-kill)$", fault)
    comps = sorted({h.rpartition("_")[0] for h in head[1:]} | {s["service"] for s in spans})
    if len(table) < 8 or not spans:
        return f"{fault}/{run.name} too little"
    write(out, f"hotel_{fault}_{run.name}{'_' + str(int(middle)) if middle else ''}", head, table, spans, lines, dict(kind=m[2] if m else "nothing", node=m[1] if m else None, fault_on=on, fault_off=stop, system=dict(names=["frontend", *(c for c in comps if c != "frontend")])))
    return "ok"


if __name__ == "__main__":
    raw, out = Path(sys.argv[1]), Path(sys.argv[2])
    jobs = [(r, out, None) for f in sorted(raw.iterdir()) if f.name != "normal" for r in sorted(f.iterdir()) if (r / "metric/metric.csv").exists()] + [(r, out, m) for r in sorted((raw / "normal").iterdir()) if (r / "metric/metric.csv").exists() for m in (180.0, 390.0)]
    with Pool(4) as p:
        got = p.map(one, jobs, chunksize=2)
    print(len(jobs), "runs", got.count("ok"), "written", [g for g in got if g != "ok"][:9])
