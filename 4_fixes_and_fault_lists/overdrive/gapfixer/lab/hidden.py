"""Many edits, most of them agreed, and a part of the gap that no recorded edit explains (factor not 1). Named at HIGH or MEDIUM must be right."""
import sys, json, random, tempfile
from concurrent.futures import ProcessPoolExecutor
import score, world
def one(a):
    code, k, leg, factor, seed = a
    if score.CODE is None: score.use(code)
    rng = random.Random(seed * 31 + k); names = rng.sample(sorted(world.FAULTS) + sorted(world.AGREED), 17); used, pick = set(), []
    for n in names:
        if world.ALL[n][:2] not in used: used.add(world.ALL[n][:2]); pick.append(n)
    pick = pick[:k + leg]
    f = 1.0 if factor == 0 else 1 + rng.choice([-1, 1]) * rng.uniform(0.004, 0.05)
    with tempfile.TemporaryDirectory() as d:
        key = world.make(d + "/c", seed, pick[:k], pick[k:], ledger_factor=1.0, tweak=None, noise=0.0)
        if factor:
            from pathlib import Path
            for n in ("ledger", "alert"):
                p = Path(d + f"/c/{n}.json"); v = json.loads(p.read_text())
                if n == "ledger": v[max(v)] = round(v[max(v)] * f, 2)
                else: v["expected"] = round(v["expected"] * f, 2) if v.get("expected") else v.get("expected")
                p.write_text(json.dumps(v))
        r = score.judge(d + "/c", key)
    return dict(k=k, leg=leg, factor=factor, f=f, seed=seed, **r)
if __name__ == "__main__":
    code, first, n, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    jobs = [(code, k, leg, fa, first + i) for k, leg in ((1, 6), (2, 6), (3, 8), (0, 9)) for fa in (0, 1) for i in range(n)]
    with ProcessPoolExecutor(int(sys.argv[5]) if len(sys.argv)>5 else 2) as ex: rows = list(ex.map(one, jobs))
    json.dump(rows, open(out, "w"))
    for k, leg in ((1, 6), (2, 6), (3, 8), (0, 9)):
        for fa in (0, 1):
            g = [r for r in rows if (r["k"], r["leg"], r["factor"]) == (k, leg, fa)]; sure = [r for r in g if r.get("band") in ("HIGH", "MEDIUM")]
            print(f"guilty {k} agreed {leg} hidden part {fa}: {len(g)} exact {sum(bool(r.get('exact')) for r in g)} sure {len(sure)} sure&wrong {sum(bool(r.get('wrong')) for r in sure)} HIGH&wrong {sum(bool(r.get('wrong')) and r['band']=='HIGH' for r in sure)} errors {sum(bool(r.get('why')) for r in g)}")
