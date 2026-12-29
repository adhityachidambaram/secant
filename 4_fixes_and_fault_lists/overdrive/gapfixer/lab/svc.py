"""A7, A6, B7 end to end: one service starts to fail; how the export writes it differs. python svc.py <code> <first seed> <n>"""
import sys, json, random, tempfile, os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/root/work/aud"); CODE = sys.argv[1]
KINDS = ["status a number", "status a word", "error mark, reply 200", "counters by code", "counters by code and path, two pods", "histogram gets slow", "counters, nothing wrong"]
def one(a):
    k, seed = a; sys.path.insert(0, CODE)
    import mk
    from mk import services, T0
    from ingest.anything import read_any
    from secant_court.court import investigate
    r = random.Random(seed * 13 + KINDS.index(k)); S = ["web", "cart", "payments", "bank", "search"]; bad = r.choice(S[1:]); d = Path(tempfile.mkdtemp())
    o = services(d / "i", culprit=bad, seed=seed); f = o / "traces.jsonl"
    keep = {"alert.json", "traces.jsonl"}
    if k in ("status a word", "error mark, reply 200"):
        t = [json.loads(x) for x in f.read_text().splitlines()]
        for x in t:
            c = x.pop("status_code"); w = r.choice(["ERROR", "INTERNAL", "Unavailable"])
            if k == "status a word": x["status"] = w if c >= 500 else "OK"
            else: x["status_code"] = 200; x["error"] = c >= 500
        f.write_text("\n".join(map(json.dumps, t)))
    if k.startswith(("counters", "histogram")):
        keep = {"alert.json", "metrics.prom"}; L = ["# TYPE rpc_requests_total counter" if not k.startswith("h") else "# TYPE rpc_duration_seconds histogram"]; c = {}
        rate = {s: r.randint(30, 500) for s in S}; share = r.uniform(.15, .6)
        for i in range(170):
            at = T0 + i * 30; on = at >= T0 + 3600 and "nothing" not in k
            for s in S:
                x = rate[s] * r.uniform(.93, 1.07); e = x * (share if on and s == bad else .01) 
                if k.startswith("h"):
                    c[s, "n"] = c.get((s, "n"), 0) + round(x); c[s, "s"] = c.get((s, "s"), 0) + x * .05 * r.uniform(.9, 1.1) * (8 if on and s == bad else 1)
                    L += [f'rpc_duration_seconds_bucket{{service="{s}",le="+Inf"}} {c[s,"n"]} {int(at*1000)}', f'rpc_duration_seconds_sum{{service="{s}"}} {c[s,"s"]:.3f} {int(at*1000)}', f'rpc_duration_seconds_count{{service="{s}"}} {c[s,"n"]} {int(at*1000)}']; continue
                for pod in (("", ) if "pods" not in k else ("p1", "p2")):
                    for path in (("", ) if "pods" not in k else ("/a", "/b")):
                        for code, v in (("500", e), ("200", x - e)):
                            q = s, pod, path, code; c[q] = c.get(q, 0) + v / (len(pod) + 1 if pod else 1)
                            L.append(f'rpc_requests_total{{service="{s}"{f",instance={chr(34)}{pod}{chr(34)},path={chr(34)}{path}{chr(34)}" if pod else ""},code="{code}"}} {c[q]:.1f} {int((at + (7 if pod == "p2" else 0))*1000)}')
        (o / "metrics.prom").write_text("\n".join(L) + "\n")
    for x in o.iterdir():
        if x.name not in keep: x.unlink()
    try: read_any(o, d / "o"); p = investigate(d / "o")
    except Exception as e: return k, "error " + type(e).__name__, None, None
    root = (p["root"] or "").partition(":")[2]; return k, "none" if not root else "right" if root == bad and "nothing" not in k else "wrong", p["band"], p["verdict"]
if __name__ == "__main__":
    first, n = int(sys.argv[2]), int(sys.argv[3])
    with ProcessPoolExecutor(int(sys.argv[4]) if len(sys.argv) > 4 else 2) as ex: got = list(ex.map(one, [(k, first + i) for k in KINDS for i in range(n)]))
    from collections import Counter
    for k in KINDS: print(k, "|", dict(Counter(f"{b} {c}" for a, b, c, _ in got if a == k)))
