"""Gap 3: 1 to 10 guilty edits at once, with and without edits that finance agreed to."""
import sys, json, random, tempfile, resource
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import score, world
def one(a):
    code, k, legit, noise, seed = a
    if score.CODE is None: score.use(code)
    rng = random.Random(seed * 7919 + k)
    names = rng.sample(sorted(world.FAULTS), k)
    taken = {world.FAULTS[n][:2] for n in names}
    ok = [n for n in sorted(world.AGREED) if world.AGREED[n][:2] not in taken]
    agreed = rng.sample(ok, min(legit, len(ok)))
    with tempfile.TemporaryDirectory() as d:
        key = world.make(d + "/c", seed, names, agreed, noise=noise)
        r = score.judge(d + "/c", key)
    return dict(k=k, legit=legit, noise=noise, seed=seed, mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, gap=round((key["ledger"] - key["observed"]) / key["ledger"], 3), guilty=names, **r)
if __name__ == "__main__":
    code, first, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ks = [int(x) for x in (sys.argv[4] if len(sys.argv) > 4 else "1,2,3,5,7,10").split(",")]
    legs = [int(x) for x in (sys.argv[5] if len(sys.argv) > 5 else "0,2").split(",")]; noises = [float(x) for x in (sys.argv[6] if len(sys.argv) > 6 else "0").split(",")]
    jobs = [(code, k, l, z, first + i) for z in noises for l in legs for k in ks for i in range(n)]
    with ProcessPoolExecutor(4) as ex: out = list(ex.map(one, jobs))
    json.dump(out, open(sys.argv[7] if len(sys.argv) > 7 else "/tmp/gap3.json", "w"), indent=0)
    g = defaultdict(list)
    for r in out: g[r["noise"], r["legit"], r["k"]].append(r)
    print("noise legit faults | cases exact partial(right,not all) any-wrong | sure&wrong sure&incomplete | bands | mean s max s replays MB")
    for key, rs in sorted(g.items()):
        e = [r for r in rs if "error" in r]; rs2 = [r for r in rs if "error" not in r]
        sure = lambda r: r["band"] in ("MEDIUM", "HIGH")
        print(*key, "|", len(rs), sum(r["exact"] for r in rs2), sum(bool(r["named"]) and not r["wrong"] and not r["exact"] for r in rs2), sum(bool(r["wrong"]) for r in rs2), "|", sum(sure(r) and bool(r["wrong"]) for r in rs2), sum(sure(r) and not r["wrong"] and not r["exact"] for r in rs2), "|",
              {b: sum(r["band"] == b for r in rs2) for b in ("HIGH", "MEDIUM", "LOW")}, "|", *(round(x, 2) for x in (sum(r["seconds"] for r in rs2) / max(len(rs2), 1), max((r["seconds"] for r in rs2), default=0), sum(r["replays"] for r in rs2) / max(len(rs2), 1))), max((r["mb"] for r in rs2), default=0), "ERR " + e[0]["error"] if e else "")
