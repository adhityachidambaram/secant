"""Learns from failures with a known culprit which signs point to the service that holds the fault, and from which belief on to be sure.

  look    turns every case into one row of signs per service and keeps it in a file; the test runs are left out unless --final is given
  train   fits, and chooses with whole systems and kinds of fault left out in turn
  test    scores the test runs that `look --final` has read, next to the order before this training, the rule and BARO

Learning: RCAEval RE1, RE2 and RE3, the first test shop without the kinds kept for the test, the drawn systems with seeds below 2000, and the learning
parts of OpenStack-RCA-Bench and MSDS. Test: the drawn systems with seeds from 8000 on (2000 to 7999 were tests that are opened), and the parts of those two that were kept. Seeds 1000 to 1999 were
the first test, which stays in reports/trained_ranker_first_test.json. The quiet signs are left out here and learned by train_quiet_signs.py. The plan is in model_evaluation_plan.md and was written before any score."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb
import numpy as np
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT.parent), str(ROOT / "extraction_scripts"), str(ROOT / "reconstructed_incidents/testbed")]

from bench.rcaeval import as_published, cases, load  # noqa: E402
from bench.stats import mcnemar, wilson  # noqa: E402
from secant_court.paths import Span, follow, span  # noqa: E402
from secant_court.said import listen  # noqa: E402
from secant_court.stops import called  # noqa: E402
from secant_court.signs import NAMES, QUIET, failing, may_be_certain, signs  # noqa: E402
from secant_court.telemetry import Telemetry, also_known, baro, levels, order_by_rule, read, speaks, split_name  # noqa: E402

SHOP = ("cpu_burn", "dependency_slow", "rate_limit", "lock_wait", "cache_miss_storm", "schema_dropped_column", "traffic_surge", "memory_leak", "permission_revoked", "busy_day")
KEPT = ("disk_full", "one_at_a_time", "storm", "wrong_reply")
STRENGTHS = (0.05, 0.02, 0.01, 0.005, 0.002, 0.001)
OWN, OWN_WEIGHT = ("systems", "shop", "shop variations"), 3.0  # the recordings made here, against one of the public ones
STARTING = {"asks again and again": 6.0, "answers, then its asker fails": 6.0}  # as the third test tried them
MEANING = {"silent": 6.0, "no longer reached": 6.0, "late after answering": 6.0, "loses time": 6.0, "failures begin here": 6.0, "short jump, twice the next": 6.0, "asks and is refused": 12.0, "alone is refused": 6.0, "refuses everybody": 6.0, "reached by nobody": 6.0, "alone does not reach another": 12.0, "asks a living one in vain": 6.0,
           "went down": 6.0, "first to go down or come up": 6.0, "came up again": 3.0, **STARTING}
WANTED, LEAST_WANTED = 0.98, 0.95  # of the services named with certainty have to be right: on average over the families, and in each of them, so that a large one cannot hide a small one
LOWEST = 0.94  # the first test had 93% right where the left-out cases had promised 98%, so the limit does not go below the one of then
FAMILIES = {"systems": "new kinds of fault", "systems, known kinds": "known kinds of fault", "shop": "shop", "shop variations": "shop"}  # all others are public recordings
BEFORE = json.loads((ROOT / "metadata/signs_first_training.json").read_text(encoding="utf-8"))["weights"]


def lines_of(folder: Path, since: float) -> list[tuple[float, str, str, str, int]]:
    if (file := folder / "logs.jsonl").exists():
        found = (json.loads(x) for x in file.read_text(encoding="utf-8").splitlines())
        return [(r["time"], r["service"], r["level"], r["message"], r["count"]) for r in found]
    if (file := folder / "logs.parquet").exists():
        with duckdb.connect() as con:
            con.execute("SET threads = 2")
            found = con.execute(r"""SELECT min(timestamp)::DOUBLE, container_name, '', text, count(*)::INT, max(timestamp)::DOUBLE FROM (SELECT timestamp, container_name, timestamp >= ? AS later,
                regexp_replace(left(message::VARCHAR, 400), '\d+\.\d+|\d{4,}', '0', 'g') AS text FROM read_parquet(?) WHERE message IS NOT NULL) GROUP BY container_name, later, text""", [since, str(file)]).fetchall()
            return [r[:5] for r in found] + [(max((r[5] for r in found), default=0.0), "", "", "", 0)]
    return []


def spans_of(folder: Path) -> list[Span]:
    if (file := folder / "traces.jsonl").exists():
        return [s for x in file.read_text(encoding="utf-8").splitlines() if (s := span(json.loads(x)))]
    if (file := folder / "traces.parquet").exists():
        with duckdb.connect() as con:
            con.execute("SET threads = 2")
            chosen = "SELECT traceID FROM (SELECT DISTINCT traceID FROM read_parquet($1)) ORDER BY hash(traceID) LIMIT 2000"
            return [Span(*r) for r in con.execute(f"""SELECT traceID, serviceName, startTime / 1e6, duration / 1e6, coalesce(statusCode, 0)::INT, spanID, coalesce(parentSpanID, '')
                FROM read_parquet($1) WHERE traceID IN ({chosen})""", [str(file)]).fetchall()]
    return []


def one(job: dict) -> list[dict]:
    folder = job.pop("folder")
    if (folder / "truth.json").exists():
        truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
        t = read(folder / "telemetry.csv") if (folder / "telemetry.csv").exists() else Telemetry([], {})
        since, stop = truth["fault_on"], sum(x < truth["fault_off"] for x in t.times)
        t = Telemetry(t.times[:stop], {k: v[:stop] for k, v in t.series.items()})
        published, stop_at = baro(t, since), truth["fault_off"]
        lines = [x for x in lines_of(folder, since) if x[0] < truth["fault_off"]]
    else:
        t, since = load(folder)
        published, lines, stop_at = baro(as_published(t, since), since), lines_of(folder, since), float("inf")
    moves, rows = levels(t, since), []
    rule, sent = [r.node for r in order_by_rule(moves)], {split_name(c)[0] for c in t.series}
    spans = [s for s in spans_of(folder) if s.start < stop_at]
    ways = follow(spans, since)
    said = listen(lines, since, sent | {x[1] for x in lines if x[1]} | {s.service for s in spans})
    for name, heard, seen in (("all", said, ways), ("logs", said, {}), ("readings", {}, {})):
        if (name == "all" and not spans) or (name == "logs" and not lines) or (name == "readings" and not t.times):
            continue
        extra = [n for n in also_known(heard, seen) if n not in moves]
        if not t.times:
            job = job | dict(right=[n for n in extra if plain(n) in {plain(r) for r in truth["also"] + [truth["node"]]}] or [truth["node"]])
        rows.append(job | dict(has=name, rule=rule + extra, baro=published, failing=bool(failing(moves)), speaks=speaks(moves, heard, seen), signs=signs(moves | {n: [] for n in extra}, rule[0] if rule else None, heard, seen)))
    return rows


def plain(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", called(name).lower())


def look(outside: list[Path], out: Path, final: bool, together: int, part: str) -> None:
    jobs = []
    for base, source in (("reconstructed_incidents/runs", "shop"), ("synthetic_scenarios/cases", "shop variations"), ("reconstructed_incidents/systems", "systems")):
        for folder in sorted((ROOT / base).iterdir()) if (ROOT / base).exists() else []:
            if part in ("outside", "logs") or not (folder / "truth.json").exists():
                continue
            truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
            if not truth.get("answerable", True):
                continue
            parents = {p.rsplit("_", 1)[0] for p in truth.get("setting", {}).get("together", [truth.get("parent", truth["run"])])}
            test = truth["seed"] >= 8000 if source == "systems" else not parents <= set(SHOP)
            if test == final and (truth["node"] or source == "systems"):
                fold = f"system {truth['seed'] % 5}" if source == "systems" else f"shop {truth['kind']}"
                jobs.append(dict(source=source, case=folder.name, kind=truth["kind"], right=[n for n in (truth["node"], *truth["also"]) if n], fold=fold, folder=folder))
    if not final and part in ("outside", "both"):
        for root in outside:
            jobs += [dict(source=root.name.lower(), case="/".join(folder.parts[-3:]), kind=fault, right=[service], fold=root.name.lower(), folder=folder) for folder, service, fault in cases(root)]
        jobs += [dict(source=(name := folder.name.split("_")[0]), case=folder.name, kind=fault, right=[service], fold=name, folder=folder) for folder, service, fault in cases(ROOT / "raw_datasets/benchmarks/rcaeval_hf")]
    if part in ("logs", "both"):
        for folder in sorted((ROOT / "raw_datasets/logs_with_causes" / ("test" if final else "learn")).glob("*/*")):
            truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
            jobs.append(dict(source=folder.parent.name, case=folder.name, kind=truth["kind"], right=[truth["node"]], fold=folder.parent.name, folder=folder))
    with ProcessPoolExecutor(together) as pool:
        rows = [r for found in pool.map(one, jobs, chunksize=2) for r in found]
    out.write_text(json.dumps(rows), encoding="utf-8")
    count = defaultdict(int)
    for r in rows:
        count[r["source"], r["has"], r["speaks"]] += 1
    print(*sorted(count.items()), sep="\n")


def table(row: dict) -> tuple[np.ndarray, np.ndarray]:
    return np.array([row["signs"][n] for n in row["rule"]]), np.array([n in row["right"] for n in row["rule"]])


def fit(rows: list[dict], strength: float, use: np.ndarray, begin: np.ndarray) -> np.ndarray:
    """The chance of each service is its share of exp(score) within its own incident, so systems of any size count alike. A source counts by the square root of its size.
    Learning begins at what the signs mean and moves away from there only as far as the failures say: so a sign keeps its worth for a kind of fault that was never seen."""
    rows, size = [r for r in rows if any(n in r["right"] for n in r["rule"])], defaultdict(int)
    for r in rows:
        size[r["source"]] += 1
    data = [(x * use, y) for x, y in map(table, rows)]
    weight = np.array([(OWN_WEIGHT if r["source"] in OWN else 1.0) / size[r["source"]] ** 0.5 for r in rows])
    start = np.concatenate([[0], np.cumsum([len(y) for _, y in data])])[:-1]
    x, y, c = np.vstack([d[0] for d in data]), np.concatenate([d[1] for d in data]), weight / weight.sum()
    of = np.repeat(np.arange(len(data)), [len(d[1]) for d in data])

    def loss(w: np.ndarray) -> tuple[float, np.ndarray]:
        z = x @ w
        p = np.exp(z - np.maximum.reduceat(z, start)[of])
        p /= np.add.reduceat(p, start)[of]
        inside = np.maximum(np.add.reduceat(p * y, start), 1e-12)
        return strength * (w - begin) @ (w - begin) - c @ np.log(inside), 2 * strength * (w - begin) - x.T @ (c[of] * (p * y / inside[of] - p))
    return minimize(loss, begin.copy(), jac=True, method="L-BFGS-B", options=dict(maxiter=500)).x


def ranked(row: dict, w: np.ndarray) -> tuple[list[str], float]:
    """As telemetry.order does it, with the belief in the first."""
    if not row["speaks"]:
        return row["rule"], 0.0
    z = table(row)[0] @ w
    p = np.exp(z - z.max())
    return [row["rule"][i] for i in np.argsort(-z, kind="stable")], float(p.max() / p.sum())


def earlier(row: dict) -> list[str]:
    """The order before this training: sixteen signs, and only where failures are reported."""
    if not row["failing"]:
        return row["rule"]
    kept = [n for n in row["rule"] if any(row["signs"][n][:16])]
    return sorted(kept, key=lambda n: -sum(w * x for w, x in zip(BEFORE.values(), row["signs"][n])))


def place(names: list[str], right: list[str]) -> int:
    return next((i + 1 for i, n in enumerate(names) if n in right), 99)


def share(places: list[int], k: int = 1) -> float:
    return sum(p <= k for p in places) / len(places) if places else float("nan")


def certain(row: dict, names: list[str], belief: float, limit: float) -> bool:
    return bool(names) and row["speaks"] and belief >= limit and may_be_certain(dict(zip(NAMES, row["signs"][names[0]])))


def surely(out: list[tuple[dict, list[str], float]]) -> tuple[float, dict[str, list[int]]]:
    """The lowest belief from which the wanted share is right, with the counts for every family: right, named with certainty, all."""
    best = (1.01, {})
    for limit in np.arange(0.99, LOWEST - 0.001, -0.01):
        count = defaultdict(lambda: [0, 0, 0])
        for r, names, belief in out:
            if r["speaks"]:
                sure, ok = certain(r, names, belief, limit), place(names, r["right"]) == 1
                count[FAMILIES.get(r["source"], "public")] = [a + b for a, b in zip(count[FAMILIES.get(r["source"], "public")], (int(sure and ok), int(sure), 1))]
        told = [a / b for a, b, _ in count.values() if b]
        if len(told) < len(count) or np.mean(told) < WANTED or min(told) < LEAST_WANTED:
            continue
        best = (round(float(limit), 2), dict(count))
    return best


def left_out(rows: list[dict], strength: float, use: np.ndarray, begin: np.ndarray) -> list[tuple[dict, list[str], float]]:
    """Every case ordered by weights that never saw its group: a drawn system, a kind of the shop, or one part of RCAEval (left_out_by_system.py leaves out all parts of a system). The drawn systems are ordered twice, with and
    without their kind of fault among the learned ones."""
    out = []
    for fold in sorted({r["fold"] for r in rows}):
        mine = [r for r in rows if r["fold"] == fold]
        if fold.startswith("system"):
            w = fit([r for r in rows if r["fold"] != fold and r["speaks"]], strength, use, begin)
            out += [(r | dict(source="systems, known kinds"), *ranked(r, w)) for r in mine]
        if fold.startswith("system"):
            for kind in sorted({r["kind"] for r in mine}):
                w = fit([r for r in rows if r["fold"] != fold and r["kind"] != kind and r["speaks"]], strength, use, begin)
                out += [(r, *ranked(r, w)) for r in mine if r["kind"] == kind]
        else:
            w = fit([r for r in rows if r["fold"] != fold and r["speaks"]], strength, use, begin)
            out += [(r, *ranked(r, w)) for r in mine]
    return out


def judged(job: tuple) -> tuple:
    rows, strength, use, begin, name = job
    out = left_out(rows, strength, use, begin)
    groups = defaultdict(list)
    for r, names, belief in out:
        groups[f"{r['source']}, {r['has']}"].append((place(names, r["right"]), belief))
    return name, strength, {g: round(share([p for p, _ in v]), 3) for g, v in sorted(groups.items())}, out


def train(rows: list[dict], out: Path) -> None:
    rows = [r for r in rows if r["right"]]
    every, readings = np.array([n not in QUIET for n in NAMES], float), np.array([i < 16 for i in range(len(NAMES))], float)
    begin = np.array([MEANING.get(n, 0.0) for n in NAMES])
    jobs = [(rows, s, use, start, name) for name, use, start in (("all signs", every, begin), ("without their meaning", every, 0 * begin), ("readings only", readings, 0 * begin)) for s in STRENGTHS]
    with ProcessPoolExecutor(9) as pool:
        tried = list(pool.map(judged, jobs))
    rule, was = defaultdict(list), defaultdict(list)
    for r in rows:
        g = f"{r['source']}, {r['has']}"
        rule[g].append(place(r["rule"], r["right"]))
        was[g].append(place(earlier(r), r["right"]))
    print("rule", {g: round(share(v), 3) for g, v in sorted(rule.items())})
    print("before", {g: round(share(v), 3) for g, v in sorted(was.items())})
    for name, s, scores, _ in tried:
        print(name, s, f"mean {np.mean(list(scores.values())):.4f}", scores)
    mean = lambda t: float(np.mean(list(t[2].values())))
    signs_all = [t for t in tried if t[0] == "all signs"]
    best = max((t for t in signs_all if mean(t) >= max(map(mean, signs_all)) - 0.001), key=lambda t: t[1])  # of equals the one that stays nearest to the meaning
    limit, sure = surely(best[3])
    w = fit([r for r in rows if r["speaks"]], best[1], every, begin)
    out.write_text(json.dumps(dict(strength=best[1], learned_from=sum(r["speaks"] for r in rows), left_out_in_turn=best[2], sure_from=limit, right_of_those_named_with_certainty_and_all={k: v for k, v in sorted(sure.items())}, weights={n: round(float(x), 4) for n, x in zip(NAMES, w)}), indent=1) + "\n", encoding="utf-8", newline="\n")
    print("kept", best[1], "sure from", limit, sure, *sorted(((round(float(x), 2), n) for n, x in zip(NAMES, w)), key=lambda p: -abs(p[0])), sep="\n  ")
    miss = defaultdict(lambda: [0, 0])
    for r, names, _ in best[3]:
        if r["has"] == "all":
            miss[r["source"], r["kind"]][0] += place(names, r["right"]) == 1
            miss[r["source"], r["kind"]][1] += 1
    print(*(f"{s} {k}: {a} of {b}" for (s, k), (a, b) in sorted(miss.items()) if a < b), sep="\n")


def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("step", choices=("look", "train", "test"))
    ask.add_argument("--signs", type=Path, nargs="+", required=True, help="the files of signs that `look` writes")
    ask.add_argument("--outside", type=Path, nargs="*", default=[], help="unpacked RE1-OB, RE1-SS, RE1-TT and RE2-SS")
    ask.add_argument("--weights", type=Path, default=ROOT.parent / "secant_court/signs.json")
    ask.add_argument("--final", action="store_true")
    ask.add_argument("--part", choices=("own", "outside", "logs", "both"), default="both")
    ask.add_argument("--together", type=int, default=5)
    a = ask.parse_args()
    if a.step == "look":
        return look(a.outside, a.signs[0], a.final, a.together, a.part)
    rows = [r for file in a.signs for r in json.loads(file.read_text(encoding="utf-8"))]
    return train(rows, a.weights) if a.step == "train" else test(rows, a.weights, ROOT / "reports/trained_ranker.json")


def test(rows: list[dict], weights: Path, out: Path) -> None:
    kept = json.loads(weights.read_text(encoding="utf-8"))
    w, groups = np.array([kept["weights"].get(n, 0.0) for n in NAMES]), defaultdict(list)
    for r in rows:
        names, belief = ranked(r, w)
        found = dict(case=r["case"], kind=r["kind"], has=r["has"], fault=bool(r["right"]), learned=place(names, r["right"]), belief=round(belief, 3), sure=certain(r, names, belief, kept["sure_from"]), before=place(earlier(r), r["right"]), rule=place(r["rule"], r["right"]), baro=place(r["baro"], r["right"]))
        base = f"{r['source']}, {r['has']}"
        for g in (base, *([f"{base}: {'kinds never learned' if r['kind'] in KEPT else 'known kinds'}", f"{base}: {r['kind']}"] if r["source"] == "systems" else [])):
            groups[g].append(found)
    result = {}
    for g, found in sorted(groups.items()):
        real = [f for f in found if f["fault"]]
        sure = [f for f in real if f["sure"]]
        entry = dict(cases=len(real), nothing_wrong=len(found) - len(real), sure_where_nothing_is_wrong=sum(f["sure"] for f in found if not f["fault"]))
        if real:
            won, lost = sum(f["learned"] == 1 != f["before"] for f in real), sum(f["before"] == 1 != f["learned"] for f in real)
            entry |= {m: [round(share([f[m] for f in real], k), 3) for k in (1, 3, 5)] for m in ("learned", "before", "rule", "baro")}
            entry |= dict(learned_95=[round(x, 3) for x in wilson(sum(f["learned"] == 1 for f in real), len(real))], won=won, lost=lost, p=round(mcnemar(lost, won), 5), sure=len(sure), sure_and_right=sum(f["learned"] == 1 for f in sure))
        result[g] = entry
        print(f"{g:44}", entry)
    out.write_text(json.dumps(dict(top="share with the faulty service among the first 1, 3, 5", scores=result, rows=[f for name in ("all", "logs", "readings") for f in groups[f"systems, {name}"]]), indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
