"""Fit and check secant_court/belief.py: from a suspect's test results to the chance that it is a cause.

python -m bench.suite build --out runs/train --seed 1001 --n 2
python -m bench.suite score --incidents runs/train --out runs/train.json --detail
python -m bench.train_belief --scored runs/train.json --test runs/fresh.json --out docs/results/belief.json

Leakage guards: whole failure families are held out, never single incidents, because incidents of one family look alike; the families in
HELD_OUT are never trained on; the threshold of the suspect list comes from predictions made by models that had not seen the family.

The list is only given for unsettled answers, and its threshold is set on those alone: over all incidents the easy ones would hide the misses."""
from __future__ import annotations

import argparse
import json
from math import ceil
from pathlib import Path

import numpy as np

from bench.stats import cluster_bootstrap, stated_against_true, wilson
from secant_court.belief import FILE, NAMES

RIDGE, FOLDS, COVERAGE = 1.0, 10, 0.9


def held_out() -> set[str]:
    from bench.scenarios import company, forge, outages
    return {*(f"forge:{k}" for k in forge.REAL7), *(f"outages:{k}" for k in outages.HELD), *(f"company:{k}" for k in company.BY_HAND),
            "movers:twin_edits", "movers:wrong_unit+legit_edit", "movers:timeout+new_kind"}


def _incidents(files: list[Path]) -> list[dict]:
    rows = [r for f in files for r in json.loads(f.read_text(encoding="utf-8"))["rows"]]
    return [r for r in rows if r["features"] and not r["false_alarm"]]


def _matrix(rows: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    x = np.array([v for r in rows for v in r["features"].values()], dtype=float)
    return x, np.array([float(sid in r["want"]) for r in rows for sid in r["features"]])


def fit(rows: list[dict]) -> np.ndarray:
    """Ridge logistic regression by Newton's method. The bias is not shrunk."""
    x, y = _matrix(rows)
    w, shrink = np.zeros(x.shape[1]), RIDGE * np.eye(x.shape[1])
    shrink[0, 0] = 1e-6
    for _ in range(50):
        p = 1 / (1 + np.exp(-np.clip(x @ w, -30, 30)))
        step = np.linalg.solve(x.T @ (x * (p * (1 - p))[:, None]) + shrink, x.T @ (p - y) + shrink @ w)
        w -= step
        if np.abs(step).max() < 1e-8:
            break
    return w


def predict(w: np.ndarray, r: dict) -> dict[str, float]:
    return {sid: float(1 / (1 + np.exp(-np.clip(np.dot(w, v), -30, 30)))) for sid, v in r["features"].items()}


def out_of_family(rows: list[dict]) -> list[dict[str, float]]:
    """Each incident is judged by a model that never saw its family."""
    families = sorted({r["family"] for r in rows})
    fold = {f: i % FOLDS for i, f in enumerate(np.random.default_rng(7).permutation(families))}
    models = [fit([r for r in rows if fold[r["family"]] != k]) for k in range(FOLDS)]
    return [predict(models[fold[r["family"]]], r) for r in rows]


def threshold_for(rows: list[dict], chances: list[dict[str, float]], coverage: float) -> float:
    """Split conformal: the largest cut-off under which the list still holds a true cause in the wanted share of incidents, with the finite-sample correction."""
    best = sorted((max((p[s] for s in r["want"] if s in p), default=0.0) for r, p in zip(rows, chances)), reverse=True)
    return best[min(ceil((len(best) + 1) * coverage), len(best)) - 1]


def said(rows: list[dict], chances: list[dict[str, float]], cut: float) -> tuple[list[float | None], list[set[str]]]:
    """What a package shows with these chances: the one of the named cause, and the names to look at."""
    return [p.get(r["root"]) for r, p in zip(rows, chances)], [{s for s, v in p.items() if v >= cut} | ({r["root"]} & p.keys()) for r, p in zip(rows, chances)]


def report(rows: list[dict], stated: list[float | None], lists: list[set[str]]) -> dict:
    out = {}
    for name, keep in dict(all=lambda r: True, settled=lambda r: r["settled"], low=lambda r: not r["settled"]).items():
        pairs = [(p, r["right"]) for r, p in zip(rows, stated) if p is not None and keep(r)]
        if pairs:
            out[name] = stated_against_true(pairs)
    if listed := [(names, r) for names, r in zip(lists, rows) if not r["settled"]]:
        holds = [bool(names & set(r["want"])) for names, r in listed]
        both = [dict(family=r["family"], hit=h) for h, (_, r) in zip(holds, listed)]
        out["suspect_list_for_unsettled_answers"] = dict(
            n=len(listed), holds_a_true_cause=round(sum(holds) / len(holds), 3), holds_95=[round(v, 3) for v in wilson(sum(holds), len(holds))],
            holds_95_by_family=[round(v, 3) for v in cluster_bootstrap(both, lambda r: r["family"], lambda rs: sum(r["hit"] for r in rs) / len(rs))],
            cause_was_recorded_at_all=round(sum(any(s in r["features"] for s in r["want"]) for _, r in listed) / len(listed), 3),
            mean_length=round(sum(len(names) for names, _ in listed) / len(listed), 2), first_name_right=round(sum(r["right"] for _, r in listed) / len(listed), 3))
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scored", type=Path, nargs="+", required=True, help="results of bench.suite score --detail, for training")
    ap.add_argument("--test", type=Path, nargs="*", default=[], help="results on a fresh seed, only looked at once the model is fixed")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--save", action="store_true", help="write the weights the Court uses")
    a = ap.parse_args(argv)
    apart = held_out()
    rows = [r for r in _incidents(a.scored) if r["family"] not in apart]
    chances = out_of_family(rows)
    unsettled = [(r, p) for r, p in zip(rows, chances) if not r["settled"]]
    cut = threshold_for([r for r, _ in unsettled], [p for _, p in unsettled], COVERAGE)
    weights = fit(rows)
    quiet = [r["right"] for f in a.scored for r in json.loads(f.read_text(encoding="utf-8"))["rows"] if r["verdict"] == "FALSE_ALARM"]
    result = dict(trained_on=dict(incidents=len(rows), suspects=sum(len(r["features"]) for r in rows), families=len({r["family"] for r in rows})), wanted_coverage=COVERAGE, threshold=round(cut, 4),
                  weights={n: round(float(v), 3) for n, v in zip(NAMES, weights)}, out_of_family=report(rows, *said(rows, chances, cut)))
    for f in a.test:
        fresh = _incidents([f])
        for name, part in (("families_never_trained_on", [r for r in fresh if r["family"] in apart]), ("known_families_new_seed", [r for r in fresh if r["family"] not in apart])):
            if part:
                result[f"{f.stem}: {name}"] = report(part, *said(part, [predict(weights, r) for r in part], cut))
        result["in_the_packages"] = report(fresh, [r["calibrated_p"] for r in fresh], [set(r["suspect_set"] or ()) for r in fresh])
    used = json.loads(FILE.read_text(encoding="utf-8"))
    moves = {n: round(abs(float(v) - u), 4) for n, v, u in zip(NAMES, weights, used["weights"])}
    result["against_the_weights_in_use"] = dict(moved_by_more_than_a_hundredth=[n for n, m in moves.items() if m > 0.01], largest_move=max(moves.values()), threshold_in_use=used["threshold"])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")
    if a.save:
        measured = result["out_of_family"]["suspect_list_for_unsettled_answers"]["holds_a_true_cause"]
        FILE.write_text(json.dumps(dict(weights=[round(float(v), 4) for v in weights], names=list(NAMES), threshold=round(cut, 4), coverage=measured,
                                        measured_on=f"{len(unsettled)} unsettled built incidents, each judged by a model that never saw its failure family",
                                        false_alarm_right=round((sum(quiet) + 1) / (len(quiet) + 2), 3)), indent=1), encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in result.items() if k != "weights"}, indent=1))


if __name__ == "__main__":
    main()
