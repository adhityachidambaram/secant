"""Is anything happening at all? The same question is asked of earlier moments in the system's own past, where nothing was reported: only what stands out more than it did then counts.
python calm_study.py <source>...  writes ~/data/od/calm_<source>.pkl: for every case the strength at the start and at earlier moments."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import pickle, sys, warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
warnings.filterwarnings("ignore")
H = Path.home() / "data"; OUT = H / "od"; OUT.mkdir(exist_ok=True)
def matrix(o):
    from secant_court.points import kind_of
    cols, node, kind = [], [], []
    for c, v in o.series.items():
        n, _, m = c.rpartition("_"); k = kind_of(m)
        if k is None: continue
        a = np.array([np.nan if x is None else x for x in v], float)
        if np.isfinite(a).sum() >= 6: cols.append(a); node.append(n); kind.append(k)
    return np.array(cols), np.array(node), np.array(kind), np.array(o.times, float)
def shifts(X, t, at, stop, begin=None):
    """how many usual swings every reading's middle lies off after `at`, against all before it"""
    b, a = X[:, (t < at) & (t >= (begin or -1e18))], X[:, (t >= at) & (t < stop)]
    if b.shape[1] < 4 or not a.shape[1]: return np.zeros(len(X))
    nb, na = np.isfinite(b).sum(1), np.isfinite(a).sum(1)
    m = np.nanmedian(b, 1); d = 1.4826 * np.nanmedian(abs(b - m[:, None]), 1)
    swing = np.maximum(np.maximum(d, .05 * abs(m)), 1e-3 * np.nanmax(abs(b), 1) + 1e-9)
    w = np.nanmedian(a, 1); half = a[:, :max(1, (a.shape[1] + 1) // 2)]; e = np.nanmedian(half, 1) if half.shape[1] else w
    z = np.where(abs(w - m) >= abs(e - m), w - m, e - m) / swing
    return np.where((nb >= 4) & (na >= 1), np.nan_to_num(z), 0)
def one(job):
    import build5, random
    from build import calm, compact
    from features import thin
    f, source = job; o = pickle.loads(f.read_bytes()) if f.suffix == ".pkl" else build5.folder(f, source)
    KEEP = float(os.environ.get("KEEP", 1))
    if KEEP < 1: o = thin(o, KEEP, random.Random(f"{o.name} {KEEP}"))
    both = [o] + ([calm(o)] if source in ("rcaeval", "older") and o.right and o.since - o.times[0] > 200 else [])
    return [x for q in both if (x := study(q, source, q is not o))]
def study(o, source, made=False):
    X, node, kind, t = matrix(o); got = []
    if not len(X): return None
    if (t < o.since).sum() < 3 or t[-1] < o.since: return None
    step = np.median(np.diff(t)); before = o.since - t[0]; A = max(min(t[-1] - o.since + step, before / 4), 2 * step)
    K = int(min(12, before // A)); W = [(o.since, o.since + A)] + [(o.since - (k + 1) * A, o.since - k * A) for k in range(K)]
    med = np.array([np.nanmedian(X[:, (t >= a) & (t < b)], 1) if ((t >= a) & (t < b)).any() else np.full(len(X), np.nan) for a, b in W], np.float32)
    past = X[:, t < o.since]; m = np.nanmedian(past, 1); mad = 1.4826 * np.nanmedian(abs(past - m[:, None]), 1); top = np.nanmax(abs(past), 1); moments = [a for a, b in W]
    from secant_court import points as P
    names = sorted(set(node) | {s.service for s in o.spans} | {x[1] for x in o.lines if x[1]}); s = P.count(o.times, o.series, o.since, o.spans, o.lines, names)
    fail = [(np.mean([q.failed for q in o.spans if m <= q.start < m + A]) if any(m <= q.start < m + A for q in o.spans) else np.nan) for m in moments]
    return dict(name=o.name + (" calm" if made else ""), source=source, right=o.right, node=node, kind=kind, med=med, mid=m, mad=mad, top=top, A=A, before=before, step=step, news=float(s["its lines tell something new"].max()), fail=fail, n=len(names), missing=float(max(s["first missing"].max(), 0)), firstfail=float(s["fails with nobody below failing"].max()))
def older():
    K = Path.home() / "work/r7code/SECANT_RESEARCH"; sys.path[:0] = [str(K / "breaking_kit"), str(K / "benchmarking")]
    import guard, third_test as tt; got = {}
    for name, (first, last, new, studied) in guard.TESTS.items():
        tt.TEST.update(first=first, last=last, new=new, studied=studied, alert=True)
        for f in tt.recordings(): got[f] = 1
    return list(got)
if __name__ == "__main__":
    dirs = dict(teastore=H / "final/teastore", petshop=H / "r3/petall", social=H / "r3/socialonly", hotel=H / "r3/hotel", dejavud=H / "r3/dejavud", live2=H / "final2/live", oldfinal=H / "final/live", practice2=H / "practice2", B=H / "final3/B", A1=H / "final3/A1", A2=H / "final3/A2", IT=H / "final3/IT", rcaeval=None, older=None)
    with ProcessPoolExecutor(4) as p:
        for s in sys.argv[1:]:
            fs = [f for f in sorted(dirs[s].iterdir()) if (f / "truth.json").exists()] if dirs[s] else sorted((H / "cache").glob("rcaeval*.pkl")) if s == "rcaeval" else older()
            r = [x for y in p.map(one, [(f, s) for f in fs], chunksize=2) for x in y]; (OUT / f"calm_{s}{os.environ.get('TAG', '')}.pkl").write_bytes(pickle.dumps(r, 5)); print(s, len(r), "moments", np.mean([len(x["med"]) for x in r]).round(1), "calm", sum(not x["right"] for x in r), flush=True)
