"""Scores Secant on the measured test runs and on their variations: is something wrong, where, and since when?

The ranking and the limit for a clear rise are imported from secant_court/telemetry.py as they stand.

python SECANT_RESEARCH/benchmarking/score_testbed.py"""
from __future__ import annotations

import json
import statistics
import sys
import time
from bisect import bisect_left
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from math import inf
from pathlib import Path

from sklearn.metrics import average_precision_score

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent))

from bench.stats import cluster_bootstrap  # noqa: E402
from secant_court.court import run_info  # noqa: E402
from secant_court.signs import failing  # noqa: E402
from secant_court.telemetry import CLEAR_RISE, Telemetry, baro, levels, order, read, split_name  # noqa: E402

KNOWN, COMBINED = {"cpu_burn", "memory_leak", "dependency_slow", "network_delay"}, {"two_faults", "retry_storm", "compound"}


def track(kind: str) -> str:
    return "nothing to find" if kind in ("nothing_wrong", "busy_day") else "known family" if kind in KNOWN else "new combination" if kind in COMBINED else "unseen mechanism"


def judge(folder: Path) -> dict:
    truth, t = json.loads((folder / "truth.json").read_text(encoding="utf-8")), read(folder / "telemetry.csv")
    since, off = truth["fault_on"], bisect_left(t.times, truth["fault_off"])
    seen = Telemetry(t.times[:off], {k: v[:off] for k, v in t.series.items()})
    started = time.perf_counter()
    moves = levels(seen, since)
    ranked = order(moves)
    took = time.perf_counter() - started
    right = {truth["node"], *truth["also"]} - {None}
    place = lambda names: next((i + 1 for i, n in enumerate(names) if n in right), None)
    names, published = [r.node for r in ranked], baro(seen, since)
    score = max((r.rise for r in ranked), default=0.0)
    began = [m.since for m in moves.get(truth["node"], []) if m.since is not None] if truth["node"] else []
    cut = bisect_left(t.times, since)
    calm = Telemetry(t.times[:cut], {k: v[:cut] for k, v in t.series.items()})
    still = levels(calm, calm.times[int(cut * 0.6)]) if cut >= 20 else {}
    quiet = order(still)
    return dict(run=truth["run"], parent=truth.get("parent", truth["run"]), kind=truth["kind"], change=truth.get("change", "as recorded"), level=truth["evidence_level"], track=track(truth["kind"]), answerable=truth.get("answerable", True), wrong=bool(truth["node"]) or truth["surge"] > 2, node=truth["node"], also=truth["also"],
                first=names[0] if names else None, first_measure=ranked[0].move.measure if ranked else None, clear=score >= CLEAR_RISE or bool(failing(moves)), score=min(score, 50.0) if score != inf else 50.0, secant=place(names), baro=place(published), nodes=len({split_name(c)[0] for c in t.series}), ranked=len(names),
                delay=round(min(began) - since, 1) if began else None, calm_checked=bool(quiet), calm_alarm=bool(quiet and (max(r.rise for r in quiet) >= CLEAR_RISE or failing(still))), seconds=round(took, 4))


def summary(rows: list[dict]) -> dict:
    out = dict(cases=len(rows))
    find = [r for r in rows if r["node"] and r["answerable"]]
    if find:
        family = lambda r: r["kind"]
        for m in ("secant", "baro"):
            top = {f"top{k}": round(sum((r[m] or 99) <= k for r in find) / len(find), 3) for k in (1, 3, 5)}
            out[m] = top | dict(top1_95_by_mechanism=[round(x, 3) for x in cluster_bootstrap(find, family, lambda rs, m=m: sum(r[m] == 1 for r in rs) / len(rs))])
        out |= dict(to_locate=len(find), chance_top1=round(sum((1 + len(r["also"])) / r["nodes"] for r in find) / len(find), 3))
        clear = [r for r in find if r["clear"]]
        out["when_clear"] = dict(cases=len(clear), right=round(sum(r["secant"] == 1 for r in clear) / len(clear), 3) if clear else None)
        delays = [r["delay"] for r in find if r["delay"] is not None and r["delay"] >= 0]
        out["delay_seconds"] = dict(cases=len(delays), median=round(statistics.median(delays), 1) if delays else None)
    told = [r for r in rows if r["answerable"]]
    tp, fp, fn = sum(r["wrong"] and r["clear"] for r in told), sum(not r["wrong"] and r["clear"] for r in told), sum(r["wrong"] and not r["clear"] for r in told)
    out["detection"] = dict(found=tp, missed=fn, false_alarms=fp, precision=round(tp / (tp + fp), 3) if tp + fp else None, recall=round(tp / (tp + fn), 3) if tp + fn else None, f1=round(2 * tp / (2 * tp + fp + fn), 3) if tp + fp + fn else None)
    calm = [r for r in rows if r["calm_checked"]]
    out["healthy_windows"], out["healthy_false_alarms"] = len(calm), sum(r["calm_alarm"] for r in calm)
    if len({r["wrong"] for r in told}) == 2:
        out["average_precision"] = round(float(average_precision_score([r["wrong"] for r in told], [r["score"] for r in told])), 3)
    cannot = [r for r in rows if not r["answerable"]]
    if cannot:
        out["cannot_be_answered"] = dict(cases=len(cannot), names_someone_clearly=sum(r["clear"] for r in cannot))
    return out


def main() -> None:
    sets = dict(recorded=ROOT / "reconstructed_incidents/runs", variations=ROOT / "synthetic_scenarios/cases")
    result = dict(engine=run_info(False), clear_rise=round(CLEAR_RISE, 4))
    with ProcessPoolExecutor(6) as pool:
        for name, where in sets.items():
            rows = list(pool.map(judge, sorted(p for p in where.iterdir() if (p / "truth.json").exists()), chunksize=8))
            groups = defaultdict(list)
            for r in rows:
                for g in ("all", f"track: {r['track']}", f"mechanism: {r['kind']}", f"change: {r['change']}"):
                    groups[g].append(r)
            result[name] = dict(evidence_level=rows[0]["level"], scores={g: summary(v) for g, v in sorted(groups.items())}, rows=rows)
            print("\n##", name)
            for g, s in result[name]["scores"].items():
                print(f"{g:34} n={s['cases']:3} " + (f"secant {s['secant']['top1']:.2f}/{s['secant']['top3']:.2f}/{s['secant']['top5']:.2f} baro {s['baro']['top1']:.2f}/{s['baro']['top3']:.2f}/{s['baro']['top5']:.2f} chance {s['chance_top1']} clear {s['when_clear']} delay {s['delay_seconds']['median']} " if "secant" in s else "") + f"detect {s['detection']['recall']}/{s['detection']['precision']} calm {s['healthy_false_alarms']}/{s['healthy_windows']} {s.get('average_precision', '')} {s.get('cannot_be_answered', '')}")
    (ROOT / "reports/testbed_scores.json").write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
