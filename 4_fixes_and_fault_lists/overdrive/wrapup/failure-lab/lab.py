#!/usr/bin/env python3
"""The Secant failure lab: makes incidents, runs Secant on them, marks the answers.

  python lab.py all  --secant main=/path/to/main --secant newest=/path/to/newest      everything: make the cases, run each version, mark, write the report
  python lab.py make --set first                                                       only make cases (sets: first, damaged, all)
  python lab.py run  --secant newest=/path                                             only run one version on the cases that are there
  python lab.py report                                                                 only mark and write the tables again

Evidence goes to <work>/evidence, answers to <work>/truth. Secant is only ever given a copy of one evidence folder, under another name.
"""
import argparse
import json
import sys
import time
import traceback
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from lab import build, degrade, score, ware  # noqa: E402

OUTAGES = dict(A=build.A, B=build.B, D=build.D, H=build.HEALTHY)
NUMBERS = dict(A=ware.W, B=ware.WM, D=ware.WD, H=ware.WH)
EACH = dict(outage=dict(A=4, B=5, D=8, H=8), number=dict(A=4, B=5, D=6, H=8))  # cases of each kind


def one(job):
    world, family, name, seed, out, truth, tag = job
    try:
        return (build if world == "outage" else ware).make(family, name, seed, Path(out), Path(truth), tag=tag) or f"not drawn: {world} {name} {seed}"
    except Exception:
        return f"broke: {world} {name} {seed} {traceback.format_exc()[-400:]}"


def _damage(job):
    t, how, out, truth = job
    return degrade.damage(t, how, Path(out), Path(truth))


def make(work: Path, which: str, seed: int, workers: int) -> None:
    out, truth = work / "evidence", work / "truth"
    out.mkdir(parents=True, exist_ok=True); truth.mkdir(exist_ok=True)
    pool = ProcessPoolExecutor(workers)
    if which in ("first", "all"):
        jobs = [(w, f, k, seed + i, str(out), str(truth), "") for w, shelf in (("outage", OUTAGES), ("number", NUMBERS)) for f, kinds in shelf.items() for k in kinds for i in range(EACH[w][f])]
        got = list(pool.map(one, jobs))
        bad = [g for g in got if isinstance(g, str)]
        print(len(got) - len(bad), "cases made,", len(bad), "not"); print("\n".join(bad))
    if which in ("damaged", "all"):
        ts = [json.loads(p.read_text()) for p in sorted(truth.iterdir())]
        base = [t for t in ts if t["family"] in "ABD" and "faults_at_once" not in t["kind"] and t["seed"] == seed and t["causes"]]
        jobs = [(t, how, str(out), str(truth)) for t in base for how in degrade.HOW]
        jobs += [(t, how, str(out), str(truth)) for t in base if t["world"] == "services" and t["kind"] != "hidden_store_without_readings" for how in degrade.FORMS]
        print(len(list(pool.map(_damage, jobs))), "damaged copies made")


def run(work: Path, name: str, code: str, workers: int, only=None) -> None:
    t = time.time()
    ids = sorted(p.name for p in (work / "evidence").iterdir())
    done = {}
    keep = work / "answers" / f"{name}.jsonl"
    keep.parent.mkdir(exist_ok=True)
    with ProcessPoolExecutor(workers) as pool, keep.open("w") as f:
        for a in pool.map(score.answer, [(str(Path(code).resolve()), str(work / "evidence" / i)) for i in ids], chunksize=4):
            f.write(json.dumps(a) + "\n")
    print(name, len(ids), "cases in", round(time.time() - t), "s")


def marks(work: Path) -> dict:
    truth = {p.stem: json.loads(p.read_text()) for p in (work / "truth").iterdir()}
    return {p.stem: [{**score.mark(truth[a["id"]], a), "world": truth[a["id"]]["world"], "of_kind": truth[a["id"]].get("of_kind"), "seconds": a["seconds"], "peak_mb": a["peak_mb"], "confidence": a.get("confidence")}
                     for a in map(json.loads, p.read_text().splitlines()) if a["id"] in truth] for p in sorted((work / "answers").glob("*.jsonl"))}


ORDER = ["right", "partly", "held back", "said all is well", "unsure and wrong", "sure and wrong", "crashed"]


def report(work: Path) -> str:
    got = marks(work)
    lines = []
    for title, key in (("By family", lambda m: (m["world"], m["family"])), ("By kind", lambda m: (m["world"], m["family"], m["kind"]))):
        lines += [f"## {title}", "", "| | Version | Cases | " + " | ".join(ORDER) + " |", "|---|---|" + "--:|" * (len(ORDER) + 1)]
        groups = sorted({key(m) for ms in got.values() for m in ms})
        for g in groups:
            for v, ms in got.items():
                c = Counter(m["result"] for m in ms if key(m) == g)
                lines.append(f"| {' / '.join(g)} | {v} | {sum(c.values())} | " + " | ".join(str(c[o]) for o in ORDER) + " |")
        lines.append("")
    text = "\n".join(lines)
    (work / "tables.md").write_text(text)
    (work / "marks.json").write_text(json.dumps(got))
    return text


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("what", choices=["all", "make", "run", "report"])
    a.add_argument("--work", type=Path, default=HERE / "work")
    a.add_argument("--set", default="all", choices=["first", "damaged", "all"])
    a.add_argument("--seed", type=int, default=100)
    a.add_argument("--workers", type=int, default=4)
    a.add_argument("--secant", action="append", default=[], help="name=/path/to/checkout")
    x = a.parse_args()
    if x.what in ("all", "make"): make(x.work, x.set, x.seed, x.workers)
    if x.what in ("all", "run"):
        for s in x.secant: run(x.work, *s.split("=", 1), x.workers)
    if x.what in ("all", "run", "report"): print(report(x.work).split("## By kind")[0])


if __name__ == "__main__":
    main()
