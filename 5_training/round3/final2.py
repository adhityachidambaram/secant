"""Round 2's final test, opened once: round 5 as it is against the frozen candidate, inside the whole Secant, on the same files. Written before it was opened.
python final2.py run <real|live>, then python final2.py read"""
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from final import exact, spread

HOME = Path.home()
SETS = {"real": HOME / "data/final2/real", "live": HOME / "data/final2/live"}
OUT, KEEPS = HOME / "data/final2/results", (1.0, 0.5, 0.25, 0.1)
CODE = {"today": (HOME / "work/r5pure", "signs"), "network": (HOME / "work/repo", "network")}
NEW, AIMED = ("log_flood", "half_replicas", "shrinking_pool", "too_large", "resolver_gone", "swapping"), ("too_small", "crash_loop", "hidden_store", "held_back")


def run(which: str) -> None:
    procs = [subprocess.Popen([sys.executable, "product.py", "--recordings", str(SETS[which]), "--code", str(code), "--places", places, "--keep", str(k), "--out", str(OUT / f"{which}_{v}_{k}.json"), "--workers", "1"], cwd=Path(__file__).parent)
             for k in KEEPS for v, (code, places) in CODE.items()]
    for p in procs:
        p.wait()


def group(which: str, c: dict) -> list[str]:
    if which == "real":
        return [("PetShop" if c["case"].startswith("petshop") else "Social Network") + (" quiet" if c["healthy"] else "")]
    kind = c["kind"]
    return ["healthy" if c["healthy"] else "two at once" if kind == "two" else "six new kinds" if kind in NEW else "aimed at" if kind in AIMED else "known kinds"]


def line(name: str, a: list[dict], b: list[dict]) -> str:
    x, y = np.array([c["right"] for c in a], bool), np.array([c["right"] for c in b], bool)
    won, lost = int((y & ~x).sum()), int((x & ~y).sum())
    lo, hi = spread(x, y)
    count = lambda f: f"{sum(map(f, a))}->{sum(map(f, b))}"
    return (f"  {name:20} n {len(a):4}  right {x.sum():3} ({x.mean():.0%}) -> {y.sum():3} ({y.mean():.0%})  won {won} lost {lost} p {exact(won, lost):.4f}  {y.mean() - x.mean():+.1%} [{lo:+.1%}, {hi:+.1%}]  "
            f"wrong name {count(lambda c: c['named'] and not c['right'])}  sure and wrong {count(lambda c: bool(c['sure_wrong']))}  sure {count(lambda c: bool(c['sure']))}  crash {count(lambda c: c['verdict'] == 'CRASH')}")


def read() -> None:
    for which in SETS:
        pooled = defaultdict(lambda: ([], []))
        for k in KEEPS:
            files = [OUT / f"{which}_{v}_{k}.json" for v in CODE]
            if not all(f.exists() for f in files):
                continue
            old, new = ({c["case"]: c for c in json.loads(f.read_text())["cases"]} for f in files)
            groups = defaultdict(lambda: ([], []))
            for n in sorted(old):
                for g in [*group(which, old[n]), "ALL HEALTHY" if old[n]["healthy"] else "ALL OUTAGES"]:
                    for where in (groups[g], pooled[g if g.startswith("ALL") else ""], *([pooled["OUTAGES, thin only"]] if k < 1 and g == "ALL OUTAGES" else [])):
                        where[0].append(old[n])
                        where[1].append(new[n])
            print(f"\n== {which}, {k:.0%} of the evidence")
            for g, (a, b) in sorted(groups.items()):
                print(line(g, a, b))
            kinds = defaultdict(lambda: [0, 0, 0])
            for n in old:
                x = kinds[old[n]["kind"]]
                x[0] += 1
                x[1] += bool(old[n]["right"])
                x[2] += bool(new[n]["right"])
            print("   ", " ".join(f"{kk} {b}->{c}/{a}" for kk, (a, b, c) in sorted(kinds.items())))
        print(f"\n== {which}, all four amounts together")
        for g, (a, b) in sorted(pooled.items()):
            if g:
                print(line(g, a, b))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    run(sys.argv[2]) if sys.argv[1] == "run" else read()
