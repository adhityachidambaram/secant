"""Turns ITBench-Lite's incidents (ibm-research/ITBench-Lite, Apache 2.0) into the recording form. Written from the layout of the files, before any answer of Secant. python itbench.py <sealed> <out>

An incident starts at the first alert about the shop itself; evidence runs from the first reading to ten minutes after the start. Never handed over: the ground truth, the alerts (only the time of the first
one is used), and the Kubernetes events and objects, because they name the tool that broke the shop. An incident with fewer than five readings before its start is left out for every version, and counted.
Right: the service that the ground truth's root group is about; for a rule or a schedule of the breaking tool the service or services it was aimed at; for flagd's settings flagd."""
from __future__ import annotations

import csv
import gzip
import json
import random
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data  # noqa: F401,E402
import yaml  # noqa: E402
from real2 import write  # noqa: E402
from secant_court.said import shape  # noqa: E402

csv.field_size_limit(1 << 27)
STEP, AFTER, MOST = 30, 600, 1500
short = lambda pod: re.sub(r"(-[0-9a-f]{7,10})?-[a-z0-9]{5}$", "", pod)
stamp = lambda t: datetime.strptime(t[:19].replace("T", " "), "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
rows = lambda f: csv.DictReader(gzip.open(f, "rt", encoding="utf-8", errors="replace", newline=""), delimiter="\t")


def first_alert(s: Path) -> float | None:
    at = []
    for a in (s / "alerts").glob("*.gz"):
        try:
            x = json.load(gzip.open(a))
        except Exception:
            continue
        for e in x.get("data", {}).get("alerts", []) if isinstance(x, dict) else x:
            label = e.get("labels", {})
            if label.get("namespace") == "otel-demo" or label.get("alertname", "").startswith("Request"):
                at.append(stamp(e["activeAt"]))
    return min(at) if at else None


def answer(s: Path, known: set[str]) -> list[str]:
    y = yaml.safe_load(gzip.open(s / "ground_truth.yaml.gz", "rt"))
    said = " ".join(g["id"] for g in y.get("groups") or (y.get("spec") or {}).get("groups") or [] if g.get("root_cause"))
    found, rest = [], said
    for n in sorted(known, key=len, reverse=True):  # the longest name first, so that valkey-cart is not read as cart
        if re.search(rf"(?<![a-z]){re.escape(n)}(?![a-z])", rest):
            found.append(n)
            rest = re.sub(rf"(?<![a-z]){re.escape(n)}(?![a-z])", " ", rest)
    return found or [n for n in sorted(known) if any(w in said for w in n.split("-") if len(w) > 4)]


def rates(series: dict, begin: float, n: int) -> list[float | None]:
    """How much a set of ever-growing counters grew in every step, added up."""
    total = [None] * n
    for points in series.values():
        last = {}
        for t, v in sorted(points):
            last[int((t - begin) // STEP)] = v
        before = None
        for i in range(n):
            if i in last:
                if before is not None and i > before[0]:
                    grew = max(last[i] - before[1], 0) if last[i] >= before[1] else last[i]
                    for j in range(before[0] + 1, i + 1):
                        total[j] = (total[j] or 0.0) + grew / (i - before[0])
                before = (i, last[i])
    return total


def pair(v: list) -> list:
    """The shop's own request counters are refreshed every second reading only: every step is the mean of itself and the one before."""
    return [None if x is None else x if i == 0 or v[i - 1] is None else (x + v[i - 1]) / 2 for i, x in enumerate(v)]


def one(job: tuple[Path, Path]) -> str:
    s, out = job
    on = first_alert(s)
    pods = [f for f in (s / "metrics").glob("pod_*.gz")]
    if on is None:
        return f"{s.name} no alert about the shop"
    read, begin = {}, 9e18
    for f in pods:
        node = short(f.name.removeprefix("pod_").removesuffix("_raw.tsv.gz"))
        got = read.setdefault(node, [])
        for r in rows(f):
            if r["metric_name"] in ("container_cpu_usage_seconds_total", "container_memory_working_set_bytes", "container_cpu_cfs_throttled_periods_total") and f"'container': '{node}'" in r["tags"] and r["value"]:
                t = stamp(r["timestamp"])
                begin = min(begin, t)
                got.append((r["metric_name"], t, float(r["value"]), f.name))
    if on - begin < 5 * STEP:
        return f"{s.name} too little before its start: {on - begin:.0f} seconds"
    begin = max(begin, on - 3600)
    begin = on - STEP * int((on - begin) // STEP)
    stop, n = on + AFTER, int((on + AFTER - begin) // STEP)
    columns = {}
    for node, got in read.items():
        by = defaultdict(lambda: defaultdict(set))
        for m, t, v, pod in got:
            if begin - STEP <= t < stop:
                by[m][pod].add((t, v))
        columns[f"{node}_cpu"] = [None if v is None else v / STEP for v in rates(by["container_cpu_usage_seconds_total"], begin, n)]
        columns[f"{node}_throttled"] = rates(by["container_cpu_cfs_throttled_periods_total"], begin, n)
        mem = [[] for _ in range(n)]
        for points in by["container_memory_working_set_bytes"].values():
            for t, v in points:
                if 0 <= (i := int((t - begin) // STEP)) < n:
                    mem[i].append(v)
        columns[f"{node}_mem"] = [max(v) if v else None for v in mem]
    for f in (s / "metrics").glob("service_*.gz"):
        node = f.name.removeprefix("service_").removesuffix("_raw.tsv.gz")
        by = defaultdict(lambda: defaultdict(set))
        for r in rows(f):
            if not r["timestamp"]:
                continue
            t = stamp(r["timestamp"])
            if r["metric_name"].endswith("_bucket") and r["value"] and "SPAN_KIND_CLIENT" not in r["tags"] and begin - 2 * STEP <= t < stop:
                key = re.sub(r"'le': '[^']*'", "", r["tags"])
                by[float(r["bucket_le"].replace("+Inf", "inf"))][key].add((t, float(r["value"])))
        if not by:
            continue
        grew = {le: pair(rates(x, begin, n)) for le, x in by.items()}
        bad = pair(rates({k: v for k, v in by[float("inf")].items() if "STATUS_CODE_ERROR" in k}, begin, n))
        all_ = grew[float("inf")]
        columns[f"{node}_workload"] = [None if v is None else v / STEP for v in all_]
        columns[f"{node}_error"] = [None if v is None else (b or 0.0) / STEP for v, b in zip(all_, bad)]
        bars = sorted(grew)
        for share, name in ((0.5, "latency-50"), (0.95, "latency-95")):
            line = []
            for i in range(n):
                v = None
                if all_[i]:
                    want, low, under = share * all_[i], 0.0, 0.0
                    for le in bars:
                        have = grew[le][i] or 0.0
                        if have >= want:
                            v = low if le == float("inf") else low + (le - low) * (want - under) / max(have - under, 1e-9)
                            break
                        low, under = le, have
                line.append(None if v is None else v / 1000)
            columns[f"{node}_{name}"] = line
    head = ["time", *sorted(columns)]
    table = [[begin + i * STEP, *(None if columns[c][i] is None else float(f"{columns[c][i]:.6g}") for c in head[1:])] for i in range(n)]
    traces = defaultdict(list)
    for r in rows(s / "otel_traces_raw.tsv.gz"):
        t = stamp(r["Timestamp"]) + float("0" + r["Timestamp"][19:29]) if len(r["Timestamp"]) > 19 else stamp(r["Timestamp"])
        if begin <= t < stop and r["ServiceName"]:
            traces[r["TraceId"]].append((r["SpanId"], r["ParentSpanId"], r["ServiceName"], t, float(r["Duration"]) / 1e9, r["StatusCode"], r["SpanAttributes"]))
    count = len(traces)
    held = random.Random(s.name).sample(sorted(traces), MOST) if count > MOST else sorted(traces)
    spans = []
    for k in held:
        by = {x[0]: x for x in traces[k]}
        for sid, up, node, t, seconds, status, tags in sorted(traces[k], key=lambda x: x[3]):
            if up in by and by[up][2] == node:
                continue
            spans.append(dict(trace=k, service=node, start=t, seconds=seconds, status=500 if status == "Error" or re.search(r"'http\.(response\.)?status_code': '5", tags) else 200))
    lines = {}
    for r in rows(s / "otel_logs_raw.tsv.gz"):
        t, text = stamp(r["Timestamp"]), (r["Body"] or "")[:400]
        if begin <= t < stop and text and r["ServiceName"]:
            level = (r["SeverityText"] or "INFO").upper()
            got = lines.setdefault((int(t // 5), r["ServiceName"], level, shape(text)), [t, text, 0])
            got[2] += 1
    lines = sorted((dict(time=t, service=node, level=level, message=text, count=k) for (_, node, level, _), (t, text, k) in lines.items()), key=lambda x: x["time"])
    comps = {h.rpartition("_")[0] for h in head[1:]} | {x["service"] for x in spans} | {x["service"] for x in lines}
    right = answer(s, comps)
    if not right:
        return f"{s.name} its answer is no part of the shop's evidence"
    write(out, "it_" + s.name.partition("-")[2].zfill(3), head, table, spans, lines, dict(kind="incident", node=right[0], fault_on=on, fault_off=stop, expect=dict(services=right), system=dict(names=["frontend-proxy", *sorted(comps - {"frontend-proxy"})])))
    return f"ok {s.name} before {(on - begin) / 60:.1f} min, {len(head) - 1} columns, {count} traces, {len(lines)} lines, right {right}"


if __name__ == "__main__":
    raw, out = Path(sys.argv[1]), Path(sys.argv[2])
    only = sys.argv[3:]
    jobs = [(s, out) for s in sorted(raw.glob("Scenario-*"), key=lambda x: int(x.name.split("-")[1])) if not only or s.name.split("-")[1] in only]
    with Pool(2) as p:
        for x in p.imap(one, jobs):
            print(x, flush=True)
