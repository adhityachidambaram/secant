"""Turns a DejaVu system (Zenodo 6955909, CC BY 4.0: rows of time, value, "component##measure", one a minute, and a list of faults) into the recording form the kit uses.
Written on system D (Train Ticket), which may be learned from; the same code opens the sealed systems A and B. python dejavu.py <D|A1|A2|B> <out>

An outage is the hour before the authors' fault time and the ten minutes after it. Quiet cases are the same length, at least half an hour from every fault, evenly spread, as many as the outages.
Measures get the words every recording uses where their meaning is plain; every other measure keeps its own name. A success rate becomes errors (requests not answered). The fault list, its dependency graph and
the authors' normalised copy are never handed over; only the component's name is the answer. A component counts as right as the authors name it, or as its service without the number of the copy."""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np

BEFORE, AFTER, AWAY, STEP = 3600, 600, 1800, 60
PLAIN = ((r"^(cost|mrt|rt|avg_time|avgtime|elapsed.*|.*response_?time.*|.*latency.*|.*duration.*)$", "latency-avg"), (r"^(succ_rate|succee_rate|success_rate|sr|ssr)$", "answered"), (r"^rr$", "replied"), (r"^(count|cnt|num|qps|tps|.*request_?count.*)$", "workload"),
         (r"^(fail_?(num|count).*|error_?(num|count).*)$", "error"))


def word(measure: str) -> str:
    low = measure.lower()
    return next((w for p, w in PLAIN if re.match(p, low)), "") or re.sub(r"[^A-Za-z0-9.]+", "-", measure).strip("-")


def rows_of(which: str, home: Path):
    """times, values, index into names; and the fault list"""
    if which == "D":
        d = np.load(home / "data/r3/d_metrics.npz")
        return d["ts"].astype(np.int64), d["val"], d["i"], list(d["names"]), list(csv.DictReader((home / "data/r3/d_raw/D/faults.csv").open()))
    import duckdb
    with zipfile.ZipFile(home / f"data/sealed3/dejavu/{which}.zip") as z:
        faults = list(csv.DictReader(io.TextIOWrapper(z.open(f"{which}/faults.csv"), "utf-8")))
        there = home / f"data/final3/raw_{which}.csv"
        there.parent.mkdir(parents=True, exist_ok=True)
        if not there.exists():
            with z.open(f"{which}/metrics.csv") as a, there.open("wb") as b:
                while part := a.read(1 << 22):
                    b.write(part)
    with duckdb.connect() as con:  # names as numbers, so that the bank's 30 million rows fit in memory
        con.execute("SET memory_limit='4GB'; SET threads=2; SET preserve_insertion_order=false")
        src = "read_csv(?, header = true, delim = ',', quote = '\"', escape = '\"')"
        con.execute(f"CREATE TABLE names AS SELECT (row_number() OVER (ORDER BY name) - 1)::SMALLINT AS i, name FROM (SELECT DISTINCT name FROM {src})", [str(there)])
        t = con.execute(f"SELECT m.timestamp::BIGINT AS t, m.value::FLOAT AS v, n.i AS i FROM {src} m JOIN names n USING (name) WHERE m.value IS NOT NULL", [str(there)]).fetchnumpy()
        names = [x for x, in con.execute("SELECT name FROM names ORDER BY i").fetchall()]
    return np.asarray(t["t"]), np.asarray(t["v"]), np.asarray(t["i"]), names, faults


def component(cause: str) -> str:
    """'docker_003 CPU' names the component and the group of measures."""
    return cause.split(" ")[0].split("##")[0].strip()


def main(which: str, out: Path) -> None:
    ts, val, idx, names, faults = rows_of(which, Path.home())
    order = np.argsort(ts, kind="stable")
    ts, val, idx = ts[order], val[order], idx[order]
    del order
    heads = []
    for n in names:
        c, _, m = str(n).partition("##")
        heads.append((c.replace("_", "-") if False else c, word(m)))
    # two measures of a component that would share a word keep their own names
    count = {}
    for h in heads:
        count[h] = count.get(h, 0) + 1
    heads = [h if count[h] == 1 else (h[0], re.sub(r"[^A-Za-z0-9.]+", "-", str(n).partition("##")[2]).strip("-")) for h, n in zip(heads, names)]
    comps = sorted({c for c, _ in heads})
    busiest = max(comps, key=lambda c: max((float(np.nansum(val[idx == i][:5000])) for i, h in enumerate(heads) if h == (c, "workload")), default=-1.0)) if any(m == "workload" for _, m in heads) else comps[0]
    times = sorted(int(float(f["timestamp"])) for f in faults)

    def write(name: str, on: int, kind: str, right: list[str]) -> bool:
        a, b = np.searchsorted(ts, [on - BEFORE, on + AFTER])
        if b - a < 50:
            return False
        steps = ((ts[a:b] - (on - BEFORE)) // STEP).astype(int)
        n = (BEFORE + AFTER) // STEP
        table = np.full((n, len(names)), np.nan, np.float32)
        table[np.clip(steps, 0, n - 1), idx[a:b]] = val[a:b]
        cols, found = [], []
        at = {h: i for i, h in enumerate(heads)}
        for i, (c, m) in enumerate(heads):
            v = table[:, i]
            if m == "replied":  # the bank gives the share of requests that got a reply beside the share that succeeded
                q = table[:, at[c, "workload"]] if (c, "workload") in at else np.full(n, 100.0)
                v, m = np.round(q * np.clip(1 - v / (100.0 if np.nanmax(np.r_[v, 0]) > 1.5 else 1.0), 0, 1), 4), "no-reply-timeout"
            if m == "answered":
                q = table[:, at[c, "workload"]] if (c, "workload") in at else np.full(n, 100.0)
                full = 100.0 if np.nanmax(np.r_[v, 0]) > 1.5 else 1.0
                v, m = np.round(q * np.clip(1 - v / full, 0, 1), 4), "error"
                if (c, "error") in at:
                    continue
            if np.isfinite(v).any():
                cols.append(f"{c}_{m}")
                found.append(v)
        if not right and kind != "nothing" or (right and not any(x.rpartition("_")[0] in right for x in cols)):
            return False
        folder = out / name
        folder.mkdir(parents=True, exist_ok=True)
        keep = [r for r in range(n) if any(np.isfinite(v[r]) for v in found)]
        with (folder / "telemetry.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["time", *cols])
            w.writerows([on - BEFORE + r * STEP, *("" if not np.isfinite(v[r]) else f"{v[r]:.6g}" for v in found)] for r in keep)
        for empty in ("traces.jsonl", "logs.jsonl"):
            (folder / empty).write_text("")
        (folder / "truth.json").write_text(json.dumps(dict(run=name, seed=0, kind=kind, node=right[0] if right else None, also=[], fault_on=on, fault_off=on + AFTER, system=dict(names=[busiest, *(c for c in comps if c != busiest)]), **({"expect": dict(services=right)} if right else {})), indent=1))
        return True

    done = left = 0
    for i, f in enumerate(faults):
        causes = [component(x) for x in re.split(r"[;,]", f["root_cause_node"]) if x.strip()]
        right = list(dict.fromkeys(x for c in causes for x in (c, re.sub(r"-\d+$", "", c)) if x in comps))
        ok = write(f"{which}_{i:03d}", int(float(f["timestamp"])), f.get("experiment_type") or f["root_cause_node"].partition(" ")[2] or "fault", right)
        done, left = done + ok, left + (not ok)
    first, last, free = int(ts[0]) + BEFORE, int(ts[-1]) - AFTER, []
    minutes = np.unique(ts // STEP)  # the record has gaps of whole days: only stretches that were recorded can be quiet cases
    held = lambda t: np.subtract(*np.searchsorted(minutes, [(t + AFTER) // STEP, (t - BEFORE) // STEP])) >= 0.8 * (BEFORE + AFTER) // STEP
    for t in range(first, last, 600):
        if held(t) and all(not (t - BEFORE - AWAY < x < t + AFTER + AWAY) for x in times) and not any(abs(t - x) < BEFORE + AFTER for x in free):
            free.append(t)
    pick = [free[int(i * len(free) / min(len(free), done))] for i in range(min(len(free), done))] if free else []
    calm = sum(write(f"{which}_quiet{i:03d}", t, "nothing", []) for i, t in enumerate(pick))
    print(which, "components", len(comps), "columns", len(names), "faults", len(faults), "written", done, "left out", left, "quiet", calm, "of", len(free), "front", busiest)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
