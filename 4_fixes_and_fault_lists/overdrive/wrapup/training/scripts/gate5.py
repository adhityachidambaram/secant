"""The engine's own signs, Secant's own gate: how many right on every system, for a set of points. Nothing is fitted."""
import os, sys, pickle
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
from pathlib import Path
import numpy as np, loso
from stack import belief
from secant_court import points as PT
loso.T3 = Path.home() / "data/tables5"
NAMES = ("its readings stopped", "memory and load both fell", "memory stepped", "reached less by its askers", "first missing", "first missing below a failing asker", "only its container, busy or held", "held back", "restarts", "processor", "own readings", "typical delay", "tail delay", "added seconds", "own time", "errors", "requests fail", "fails with nobody below failing", "new trouble in its lines", "load fell against the rest", "strongest of all signs", "how many signs lead", "its lines tell something new")
HAND = dict(zip(NAMES, (3.0, 4.0, 1.0, .5, 1.0, 1.5, .8, .5, .5, .7, .3, .4, .4, .4, .7, .4, .3, 1.5, .4, .3, .7, 1.0, 0.0)))  # as set by hand, and what learning starts from
OPEN = [NAMES.index(n) for n in ('held back', 'only its container, busy or held', 'restarts')]
ALL = ("older", "hotel", "petshop", "social", "teastore", "dejavud", "rcaeval", "live2", "oldfinal", "practice2")
SHORT = {"older": "old", "Hotel": "Hot", "PetShop": "Pet", "Social Network": "Soc", "TeaStore": "Tea", "Ticket DejaVu": "TkD", "Online Boutique": "OB*", "Sock Shop": "SS*", "Train Ticket": "TT*", "live2": "own2", "oldfinal": "own1", "practice2": "ownp"}
REAL = ("Hot", "Pet", "Soc", "Tea", "TkD")
def capped(x):
    x = x.copy(); x[:, OPEN] = np.minimum(x[:, OPEN], 1.5); return x
def table():
    rows = []
    for t in loso.load(ALL):
        p, names = belief(t); s = SHORT.get(t["sys"], SHORT.get(t["source"], t["sys"])); rows.append(dict(sys=s, copy=t["copy"][:4], x=capped(t["x"].astype(float)), y=t["y"], h=t["healthy"], p=p, names=names, kind=t["kind"], name=t["name"], nodes=t["nodes"]))
    return [t for t in rows if t["copy"] in ("whol", "thin")]
def pick(t, w, a, floor): return int(np.argmax(a * np.log(np.maximum(t["p"], floor)) + t["x"] @ w))
def run(rows, points, a=.7, floor=.005):
    w = np.array([(points or {}).get(n, 0) for n in NAMES], float); out = {}
    for t in rows:
        if t["h"]: continue
        j = pick(t, w, a, floor) if points else int(np.argmax(t["p"])); r = out.setdefault((t["sys"], t["copy"]), [0, 0]); r[0] += bool(t["names"] and t["y"][j]); r[1] += 1
    return out
def show(label, o, base=None):
    S = [s for s in dict.fromkeys(SHORT.values()) if (s, "whol") in o]
    print(f"{label[:34]:34}" + " ".join(f"{s} {o[s, 'whol'][0]:3}/{o[s, 'whol'][1]}|{o[s, 'thin'][0]:3}" for s in S) + f"  REAL {sum(o[s, 'whol'][0] for s in S if s in REAL)}|{sum(o[s, 'thin'][0] for s in S if s in REAL)} mean {np.mean([o[s, 'whol'][0] / o[s, 'whol'][1] for s in S if s in REAL]):.3f}  OWN {sum(o[s, 'whol'][0] for s in S if 'own' in s)}|{sum(o[s, 'thin'][0] for s in S if 'own' in s)}", flush=True)
if __name__ == "__main__":
    rows = table(); show("Secant's own order", run(rows, None)); show("points as they are", run(rows, HAND))
    for a in (.7, 1.0, 1.4):
        for f in (.02, .05, .1): show(f"belief {a} floor {f}", run(rows, HAND, a, f))
    for n in NAMES: show("without " + n, run(rows, {k: v for k, v in HAND.items() if k != n}))
