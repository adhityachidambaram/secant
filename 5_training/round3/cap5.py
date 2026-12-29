import sys, copy
import learn5b as B, numpy as np, multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from learn5b import *
OPEN = [NAMES.index(n) for n in ("held back", "only its container, busy or held", "restarts")]
def job(j):
    s, cap, o, pull = j; B.ROWS = [t | dict(x=np.where(np.isin(np.arange(len(NAMES)), OPEN), np.minimum(t["x"], cap), t["x"])) for t in ROWS]; return B.job((s, o, .005, pull))
if __name__ == "__main__":
    ROWS = table(); S = [s for s in SHORT.values() if any(t["sys"] == s for t in ROWS) and s not in ("own1", "ownp")]; show("Secant's own order", run([t for t in ROWS if t["sys"] in S], None))
    K = [(9, 1, .01), (2.5, 1, .01), (1.5, 1, .01), (1.5, 2, .01), (1.5, 1, .05)]; J = [(s, *k) for k in K for s in S]
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex: got = dict(zip(J, ex.map(job, J)))
    for k in K:
        o = {}
        for s in S: o |= got[(s, *k)][0]
        show(f"cap {k[0]} own {k[1]} pull {k[2]}", o)
    for k in K[2:4]: print({a: round(float(v), 2) for a, v in zip(["belief", *NAMES], got[("own2", *k)][1])})
