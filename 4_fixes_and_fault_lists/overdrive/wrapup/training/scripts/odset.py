"""One set of tables for every kind of model: each outage and each calm stretch, whole and with evidence lost in six ways. python odset.py <source>...
MCAR keeps a share at random. MAR loses a moment the more, the busier the whole system was at that moment (seen in the readings themselves). MNAR loses a reading the more, the further it lies from its own usual, and failing
requests and lines about trouble three times as often as others. MAR and MNAR lose about half, like MCAR at 50 %."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import json, pickle, random, sys, time, warnings, zlib
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
import numpy as np
warnings.filterwarnings("ignore")
import build5, calm_study as CS
from build import calm, compact
from features import table, thin
from secant_court import points as PT
from secant_court.said import reports_trouble
from gate5 import NAMES
from whether import feats
H = Path.home() / "data"; OUT = H / "od/set"; OUT.mkdir(parents=True, exist_ok=True)
CONDS = ("whole", "mcar75", "mcar50", "mcar25", "mcar10", "mar", "mnar"); KINDS = [k for k, _ in PT.KINDS]; CH = len(KINDS) + 4; BACK, ON = 16, 8
def lose(o, how, r):
    if how == "whole": return o
    if how.startswith("mcar"): return thin(o, int(how[4:]) / 100, r)
    t = np.array(o.times, float); cols = list(o.series); X = np.array([[np.nan if v is None else v for v in o.series[c]] for c in cols], float) if cols else np.zeros((0, len(t)))
    rng = np.random.default_rng(r.randrange(1 << 30)); m = np.nanmedian(X, 1, keepdims=True) if len(X) else X; s = np.nanmedian(abs(X - m), 1, keepdims=True) + .02 * abs(m) + 1e-9 if len(X) else X; Z = abs(X - m) / s if len(X) else X
    if how == "mar":
        busy = np.nanmean(np.minimum(Z, 20), 0) if len(X) else np.zeros(len(t)); p = np.argsort(np.argsort(np.nan_to_num(busy))) / max(len(t) - 1, 1); gone = rng.random(X.shape) < p[None]
        at = lambda x: p[min(max(int(np.searchsorted(t, x)) - 1, 0), len(p) - 1)] if len(p) else .5
        lost = {k: rng.random() < at(k0) for k, k0 in {q.trace: q.start for q in o.spans}.items()}; lines = [x for x in o.lines if rng.random() >= at(x[0])]
    else:
        q = np.argsort(np.argsort(np.nan_to_num(Z), 1), 1) / max(X.shape[1] - 1, 1) if len(X) else X; gone = rng.random(X.shape) < q
        bad = {x.trace for x in o.spans if x.failed}; lost = {k: rng.random() < (.75 if k in bad else .25) for k in {q.trace for q in o.spans}}; lines = [x for x in o.lines if rng.random() >= (.75 if reports_trouble(x[2], x[3]) else .25)]
    return replace(o, series={c: [None if g else v for v, g in zip(o.series[c], row)] for c, row in zip(cols, gone)}, spans=[x for x in o.spans if not lost[x.trace]], lines=lines)
def sequence(o, nodes):
    """for every service, kind of reading and stretch of time: how far from its own usual, squeezed"""
    t = np.array(o.times, float); end = max([t[-1]] if len(t) else [o.since] + [0]); end = max(end, o.since + 1.0); w = (end - o.since) / ON + 1e-6; at = {n: i for i, n in enumerate(nodes)}; S = np.zeros((len(nodes), CH, BACK + ON), np.float32); best = np.full((len(nodes), CH), -1.0)
    b = np.floor((t - o.since) / w).astype(int) + BACK if len(t) else np.zeros(0, int); ok = (b >= 0) & (b < BACK + ON); past = t < o.since if len(t) else ok
    for c, v in o.series.items():
        n, _, m = c.rpartition("_"); k = PT.kind_of(m)
        if k is None or n not in at: continue
        x = np.array([np.nan if y is None else y for y in v], float); f = np.isfinite(x); p = x[past & f]
        if len(p) < 2 or not (f & ~past).any(): continue
        mid = np.median(p); sw = max(1.4826 * np.median(abs(p - mid)), .05 * abs(mid), 1e-3 * abs(p).max() + 1e-9); z = np.sign(x - mid) * np.log1p(abs(x - mid) / sw); use = ok & f; cnt = np.bincount(b[use], minlength=BACK + ON); row = np.bincount(b[use], z[use], BACK + ON) / np.maximum(cnt, 1)
        i, j = at[n], KINDS.index(k); strength = abs(row[BACK:]).mean()
        if strength > best[i, j]: best[i, j] = strength; S[i, j] = np.clip(row, -7, 7)
    q = len(KINDS); N = np.zeros((len(nodes), 4, BACK + ON))
    for s in o.spans:
        if s.service in at and 0 <= (j := int((s.start - o.since) // w) + BACK) < BACK + ON: i = at[s.service]; N[i, 0, j] += 1; N[i, 1, j] += s.failed; N[i, 2, j] += s.seconds
    for x in o.lines:
        if x[1] in at and reports_trouble(x[2], x[3]) and 0 <= (j := int((x[0] - o.since) // w) + BACK) < BACK + ON: N[at[x[1]], 3, j] += x[4]
    use = np.maximum(N[:, 0], 1); base = N[:, 0, :BACK].mean(1, keepdims=True); S[:, q] = np.where(base > 0, np.log((N[:, 0] + .5) / (base + .5)), 0); S[:, q + 1] = N[:, 1] / use * 3
    d = N[:, 2] / use; b0 = np.median(d[:, :BACK], 1, keepdims=True); S[:, q + 2] = np.where((b0 > 0) & (N[:, 0] > 0), np.log((d + 1e-4) / (b0 + 1e-4)), 0); S[:, q + 3] = np.log1p(N[:, 3]) - np.log1p(N[:, 3, :BACK].mean(1, keepdims=True))
    return S.astype(np.float16)
def make(o, source, how, group):
    o = lose(o, how, random.Random(f"od {source} {o.name} {how}")); a = time.perf_counter(); t = table(o); b = time.perf_counter()
    if len(t["nodes"]) < 2 or (o.right and not t["y"].any()): return dict(name=o.name, source=source, sys=group, cond=how, healthy=not o.right, empty=True)
    s = PT.count(o.times, o.series, o.since, o.spans, o.lines, t["nodes"]); c = time.perf_counter()
    try: g = CS.study(o, source); g = feats(g) if g else None
    except Exception: g = None
    d = time.perf_counter(); q = sequence(o, t["nodes"]); e = time.perf_counter()
    return dict(name=o.name, source=source, sys=group, cond=how, kind=o.kind, nodes=t["nodes"], y=t["y"], healthy=not o.right, edges=t["edges"], big=np.nan_to_num(t["x"]), order=np.arange(len(t["nodes"])), known=t["known"], speaks=t["speaks"], rises=t["rises"],
                few=np.stack([s.get(k, np.zeros(len(t["nodes"]))) for k in NAMES], 1).astype(np.float32), start=g, seq=q, secs=(b - a, c - b, d - c, e - d))
def one(job):
    f, source, group, conds = job; o = compact(pickle.loads(f.read_bytes())) if f.suffix == ".pkl" else build5.folder(f, source)
    if source == "rcaeval": group = {"ob": "OB", "ss": "SS", "tt": "TT"}[o.note.get("system")]
    both = [o] + ([replace(calm(o), name=o.name + " calm")] if source == "rcaeval" and o.since - o.times[0] > 200 else [])
    return [make(q, source, c, group) for q in both for c in conds]
SRC = dict(teastore=("Tea", H / "final/teastore"), petshop=("Pet", H / "r3/petall"), social=("Soc", H / "r3/socialonly"), hotel=("Hot", H / "r3/hotel"), dejavud=("TT", H / "r3/dejavud"), live2=("own", H / "final2/live"), oldfinal=("own", H / "final/live"), practice2=("own", H / "practice2"), B=("Bank", H / "final3/B"), A1=("Net", H / "final3/A1"), A2=("Net", H / "final3/A2"), IT=("IBM", H / "final3/IT"), rcaeval=("RCA", None), older=("old", None))
if __name__ == "__main__":
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", 4))) as pool:
        for s in sys.argv[1:]:
            g, d = SRC[s]; fs = [f for f in sorted(d.iterdir()) if (f / "truth.json").exists()] if d else sorted((H / "cache").glob("rcaeval*.pkl")) if s == "rcaeval" else CS.older(); a = time.time()
            conds = CONDS if s not in ("rcaeval", "older") else ("whole", "mcar25", "mar", "mnar") if s == "rcaeval" else ("whole",)
            rows = [x for y in pool.map(one, [(f, s, g, conds) for f in fs], chunksize=1) for x in y]; (OUT / f"{s}.pkl").write_bytes(pickle.dumps(rows, 5)); print(s, len(fs), "cases", len(rows), "tables,", sum("empty" in x for x in rows), "empty,", round(time.time() - a), "s", flush=True)
