"""Phase 3: is something wrong with a service system, and from when? Detectors compared on the recordings of the drawn systems.

Each recording has about 19 seconds before its fault and 16 during it. Every detector learns what is usual from the first 12 readings only, and
then raises an alarm when two readings in a row stand out. An alarm on a healthy system, or before the fault began, is a false alarm.

Detectors, each on every reading of every service (telemetry.csv), or on the requests (traces.jsonl):
  three_sigma     distance from the usual mean, in standard deviations
  robust          distance from the usual median, in median absolute deviations
  ewma            an exponentially weighted mean (lambda 0.3) against its control limits
  cusum           two-sided cumulative sums of standardised readings (slack 0.5)
  iforest         scikit-learn's Isolation Forest on all readings of one second together
  requests        the share of failed requests and the slowest tenth of the front's answers, robustly
  by_measure      robust, with a threshold of its own for each kind of reading (cpu, memory, errors, latency, workload, connections, pool)
  vote            an alarm where at least two of robust, cusum and requests agree
  vote_by_measure an alarm where at least two of by_measure, cusum and requests agree

The threshold of each is chosen on the learning recordings (seeds below 2000) so that at most 1 healthy system in 20 raises an alarm.
The same threshold is then used, unchanged, on the second and third tests, which are opened already: those figures are a check, not a result on unseen kinds.

python SECANT_RESEARCH/benchmarking/detect_services.py --out SECANT_RESEARCH/reports/detection_services.json"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import warnings
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from secant_court import detect  # noqa: E402
SYSTEMS = ROOT / "reconstructed_incidents/systems"
USUAL_ROWS, IN_A_ROW, MOST_FALSE = detect.USUAL, detect.IN_A_ROW, 0.05
DETECTORS = ("three_sigma", "robust", "ewma", "cusum", "iforest", "requests", "by_measure", "vote", "vote_by_measure")
MEASURES = ("cpu", "mem", "error", "latency-50", "latency-90", "workload", "connection", "pool")
THIRD = ("hangs_some", "big_reply", "slow_writes", "flapping")
SECOND = ("disk_full", "one_at_a_time", "storm", "wrong_reply")


def _table(folder: Path) -> tuple[np.ndarray, np.ndarray, list[str]]:
    rows = list(csv.reader((folder / "telemetry.csv").open(encoding="utf-8")))
    head, body = rows[0], rows[1:]
    times = np.array([float(r[0]) for r in body])
    cols = [c for c in head[1:]]
    x = np.array([[float(v) if v not in ("", None) else np.nan for v in r[1:]] for r in body], float)
    return times, x, cols


def _fill(x: np.ndarray) -> np.ndarray:
    x = x.copy()
    for j in range(x.shape[1]):
        col = x[:, j]
        good = ~np.isnan(col)
        if not good.any():
            x[:, j] = 0.0
            continue
        last = col[good][0]
        for i in range(len(col)):
            if np.isnan(col[i]):
                col[i] = last
            last = col[i]
    return x


def _usual(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    base = x[:USUAL_ROWS]
    return base.mean(axis=0), np.maximum(base.std(axis=0), 1e-9 + 0.05 * np.abs(base.mean(axis=0)))


def scores(times: np.ndarray, x: np.ndarray, spans: list[dict], cols: list[str] = ()) -> dict[str, np.ndarray]:
    """Per second, how far the system stands from its usual: the largest over its readings."""
    x = _fill(x)
    mean, sd = _usual(x)
    z = np.abs(x - mean) / sd
    rz = detect.standing(x)  # the product's own measure: secant_court/detect.py
    lam, e, ewma = 0.3, mean.copy(), np.zeros_like(x)
    for i in range(len(x)):
        e = lam * x[i] + (1 - lam) * e
        ewma[i] = np.abs(e - mean) / (sd * np.sqrt(lam / (2 - lam)))
    up, down, cus = np.zeros(x.shape[1]), np.zeros(x.shape[1]), np.zeros_like(x)
    for i in range(len(x)):
        s = (x[i] - mean) / sd
        up, down = np.maximum(0, up + s - 0.5), np.maximum(0, down - s - 0.5)
        cus[i] = np.maximum(up, down)
    out = dict(three_sigma=z.max(axis=1), robust=rz.max(axis=1), ewma=ewma.max(axis=1), cusum=cus.max(axis=1))
    for m in MEASURES:
        mine = [j for j, c in enumerate(cols) if c.rpartition("_")[2] == m]
        out[f"robust {m}"] = rz[:, mine].max(axis=1) if mine else np.zeros(len(x))
    from sklearn.ensemble import IsolationForest
    keep = sd > 1e-6
    scaled = (x[:, keep] - mean[keep]) / sd[keep]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        forest = IsolationForest(n_estimators=100, random_state=0).fit(scaled[:USUAL_ROWS])
        out["iforest"] = -forest.score_samples(scaled)
    out["requests"] = _requests(times, spans)
    return out


def _requests(times: np.ndarray, spans: list[dict]) -> np.ndarray:
    """Per second: the share of failed requests, and the slowest tenth of the front's answers, each against its usual, robustly."""
    if not spans:
        return np.zeros(len(times))
    front = {}
    for s in spans:
        front.setdefault(s["trace"], s)
        if s["start"] < front[s["trace"]]["start"]:
            front[s["trace"]] = s
    edges = np.concatenate([[times[0] - 1], times])
    fail, slow = np.zeros(len(times)), np.zeros(len(times))
    starts = np.array([f["start"] for f in front.values()])
    seconds = np.array([f["seconds"] for f in front.values()])
    failed = np.array([f["status"] >= 500 for f in front.values()])
    for i in range(len(times)):
        inside = (starts > edges[i]) & (starts <= edges[i + 1])
        fail[i] = failed[inside].mean() if inside.any() else 0.0
        slow[i] = np.quantile(seconds[inside], 0.9) if inside.any() else 0.0
    out = []
    for series in (fail, slow):
        med = np.median(series[:USUAL_ROWS])
        mad = 1.4826 * np.median(np.abs(series[:USUAL_ROWS] - med))
        out.append(np.abs(series - med) / max(mad, 0.02 if series is fail else 1e-3 + 0.1 * med))
    return np.maximum(*out)


def _held(score: np.ndarray) -> np.ndarray:
    """Two seconds in a row: the smaller of the two."""
    return np.minimum(score[:-1], score[1:]) if len(score) > 1 else score


def one(folder: Path) -> dict:
    truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
    times, x, cols = _table(folder)
    spans = [json.loads(line) for line in (folder / "traces.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    found = scores(times, x, spans, cols)
    after = np.where(np.arange(len(times) - 1) >= USUAL_ROWS)[0]
    return dict(case=folder.name, kind=truth["kind"], seed=truth["seed"], healthy=not truth["node"], on=truth["fault_on"], times=times[1:].tolist(),
                held={k: _held(v).tolist() for k, v in found.items()}, after=after.tolist())


def _alarm(row: dict, name: str, limit: float, limits: dict) -> float | None:
    """The time of the first alarm after the usual readings, or None."""
    if name in ("vote", "vote_by_measure"):
        firsts = [_alarm(row, n, limits.get(n, 0), limits) for n in (("robust" if name == "vote" else "by_measure"), "cusum", "requests")]
        firsts = sorted(t for t in firsts if t is not None)
        return firsts[1] if len(firsts) >= 2 else None
    if name == "by_measure":
        firsts = [t for m in MEASURES if (t := _alarm(row, f"robust {m}", limits[f"robust {m}"], limits)) is not None]
        return min(firsts) if firsts else None
    held = row["held"][name]
    return next((row["times"][i] for i in row["after"] if held[i] > limit), None)


def judge(rows: list[dict], limits: dict) -> dict:
    out = {}
    for name in DETECTORS:
        tp = fp_healthy = early = missed = 0
        delays = []
        for r in rows:
            at = _alarm(r, name, limits.get(name, 0), limits)
            if r["healthy"]:
                fp_healthy += at is not None
            elif at is None:
                missed += 1
            elif at < r["on"]:
                early += 1
            else:
                tp += 1
                delays.append(at - r["on"])
        faults, healthy = sum(not r["healthy"] for r in rows), sum(r["healthy"] for r in rows)
        precision = tp / max(tp + fp_healthy + early, 1)
        recall = tp / max(faults, 1)
        out[name] = dict(threshold=round(limits.get(name, 0), 3), faults=faults, healthy=healthy, detected=tp, missed=missed, alarm_before_the_fault=early, healthy_with_alarm=fp_healthy,
                         precision=round(precision, 3), recall=round(recall, 3), f1=round(2 * precision * recall / max(precision + recall, 1e-9), 3),
                         false_positive_rate=round(fp_healthy / max(healthy, 1), 3), median_delay_seconds=round(float(np.median(delays)), 1) if delays else None,
                         pr_auc=_pr_auc(rows, name, limits))
    return out


def _peak(r: dict, name: str) -> float:
    return max((r["held"][name][i] for i in r["after"]), default=0.0)


def _pr_auc(rows: list[dict], name: str, limits: dict) -> float | None:
    if name in ("vote", "vote_by_measure", "by_measure"):
        return None
    from sklearn.metrics import average_precision_score
    return round(float(average_precision_score([not r["healthy"] for r in rows], [_peak(r, name) for r in rows])), 3)


def choose(rows: list[dict]) -> dict:
    """The lowest threshold at which at most 1 healthy learning system in 20 raises an alarm."""
    healthy = [r for r in rows if r["healthy"]]
    limits = {}
    for name in ("three_sigma", "robust", "ewma", "cusum", "iforest", "requests"):
        peaks = sorted(_peak(r, name) for r in healthy)
        limits[name] = float(np.quantile(peaks, 1 - MOST_FALSE)) if peaks else 0.0
    for m in MEASURES:  # the false alarms allowed are shared out among the kinds of reading
        limits[f"robust {m}"] = float(np.quantile([_peak(r, f"robust {m}") for r in healthy], 1 - MOST_FALSE / len(MEASURES)))
    return limits


def by(rows: list[dict], limits: dict, group) -> dict:
    groups = defaultdict(list)
    for r in rows:
        if not r["healthy"]:
            groups[group(r)].append(r)
    return {g: {name: sum(1 for r in rs if (t := _alarm(r, name, limits.get(name, 0), limits)) is not None and t >= r["on"]) for name in DETECTORS} | dict(cases=len(rs)) for g, rs in sorted(groups.items())}


def main() -> None:
    ask = argparse.ArgumentParser()
    ask.add_argument("--out", type=Path, required=True)
    ask.add_argument("--write", action="store_true", help="write the limits of each kind of reading to secant_court/detect.json")
    a = ask.parse_args()
    folders = [f for f in sorted(SYSTEMS.iterdir()) if (f / "truth.json").exists() and (f / "telemetry.csv").exists()]
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(one, folders, chunksize=8))
    learn = [r for r in rows if r["seed"] < 2000]
    limits = choose(learn)
    second, third = [r for r in rows if 2000 <= r["seed"] < 3000], [r for r in rows if 3000 <= r["seed"] < 4000]
    fourth, fifth = [r for r in rows if 4000 <= r["seed"] < 5000], [r for r in rows if r["seed"] >= 5000]
    result = dict(thresholds_from="learning recordings, seeds below 2000: at most 1 healthy system in 20 with an alarm", limits=limits,
                  learning=judge(learn, limits), second_test_check=judge(second, limits), third_test_check=judge(third, limits),
                  fourth_test_check=judge(fourth, limits) if fourth else {}, fifth_test_check=judge(fifth, limits) if fifth else {},
                  learning_by_kind=by(learn, limits, lambda r: r["kind"]), third_test_by_kind=by(third, limits, lambda r: r["kind"]))
    a.out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    if a.write:
        detect.FILE.write_text(json.dumps(dict(learned_from=f"{sum(r['healthy'] for r in learn)} healthy and {sum(not r['healthy'] for r in learn)} faulty learning recordings (seeds below 2000)",
                                               most_false_alarms=MOST_FALSE, limits={k: round(v, 4) for k, v in limits.items() if k.startswith("robust ")}), indent=1) + "\n", encoding="utf-8")
    for part in ("learning", "second_test_check", "third_test_check", "fourth_test_check", "fifth_test_check"):
        print(part)
        for name, v in result[part].items():
            print(f"  {name:12}", {k: v[k] for k in ("detected", "faults", "healthy_with_alarm", "healthy", "alarm_before_the_fault", "precision", "recall", "f1", "pr_auc", "median_delay_seconds")})


if __name__ == "__main__":
    main()
