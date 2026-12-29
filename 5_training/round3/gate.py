"""Points for the order, Secant's own decision for whether to name anybody. python gate.py: every system on its own, nothing is fitted here."""
import os, sys, pickle
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np, loso
from pathlib import Path
from few import NAMES, CASE
from points import fixed, P, OWN
from stack import belief, dress
loso.T3 = Path.home() / "data/tables4"
SYS = ("hotel", "petshop", "social", "teastore", "dejavud")
def table(srcs=SYS):
    return [dress(dict(t), "own+few") for t in loso.load(srcs)]
def run(rows, w, gate=None):
    out = {}
    for t in rows:
        z = t["x"] @ w; j = int(np.argmax(z)); names = t["was"][1] if gate is None else gate(t, z)
        r = out.setdefault((t["sys"], t["copy"][:4]), [0, 0, 0, 0, 0])
        if t["healthy"]: r[3] += names; r[4] += 1
        else: r[0] += bool(names and t["y"][j]); r[1] += bool(t["y"][j]); r[2] += 1
    return out
def show(label, o):
    S = sorted({s for s, _ in o}); w = [o[s, "whol"] for s in S]; th = [o[s, "thin"] for s in S]
    print(f"{label[:44]:44} " + "  ".join(f"{s[:7]} {a[0]:3}/{a[2]} ({a[1]:3}) q{a[3]}/{a[4]} |{b[0]:3}" for s, a, b in zip(S, w, th)) + f"   ALL {sum(a[0] for a in w)} ({sum(a[1] for a in w)}) q{sum(a[3] for a in w)} mean {np.mean([a[0]/a[2] for a in w]):.3f} | quarter {sum(b[0] for b in th)} q{sum(b[3] for b in th)}", flush=True)
if __name__ == "__main__":
    rows = table(); w = fixed(); alone = np.zeros_like(w); alone[0] = 1
    show("Secant's own order", run(rows, alone)); show("fixed points, Secant's gate", run(rows, w))
    names = [*OWN, *NAMES]
    for n in P:
        if n == "own belief": continue
        v = w.copy(); v[names.index(n)] = 0; show("  without " + n, run(rows, v))
