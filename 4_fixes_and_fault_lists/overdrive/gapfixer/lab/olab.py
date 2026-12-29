"""Made-up outages. Each kind has an opened set of wordings and one held back (written before the fix, not looked at while fixing).
Expected answers: TAKER the one who uses up what others share; BELOW the part that others rely on and that spoke first; TWO both parts. HEALTHY nothing.
python olab.py <code> <open|held> <first seed> <n> [kinds]"""
import sys, json, random, tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
T0 = datetime(2026, 12, 20, 9, 0, tzinfo=timezone.utc)
SHOPS = [dict(front="web", mid=["cart", "checkout", "search"], low=["orders-db", "redis", "rabbitmq"], extra=["report-export", "nightly-sync", "ledger-batch"], ext=["partner-feed", "crawler-bot"]),
         dict(front="gateway", mid=["booking", "pricing", "profile"], low=["postgres-main", "session-cache", "kafka"], extra=["invoice-run", "reindexer", "backfill"], ext=["agency-client", "scraper"]),
         dict(front="portal", mid=["claims", "documents", "eligibility"], low=["claims-db", "blobstore", "event-bus"], extra=["archive-job", "stats-rollup", "cleanup"], ext=["broker-api-client", "mobile-beta"])]
# {y} the taker, {n} {m} numbers
TAKER = dict(open=[("WARN", "{n} of {m} connections are held by {y}"), ("WARN", "connection slots exhausted, top user: {y} ({n})"), ("ERROR", "too many clients already; {y} owns {n} sessions"),
                   ("WARN", "lock on table entries held by {y} for {n} s, {k} waiting"), ("WARN", "disk 97% full, {y} wrote {n} GB in the last hour"), ("INFO", "client {y} is sending {n} requests/s, usual 12"),
                   ("WARN", "queue depth {n}, {p}% of messages published by {y}"), ("ERROR", "memory limit reached; largest key space belongs to {y} ({p}%)")],
             held=[("WARN", "pool at capacity: {y} is using {n}/{m}"), ("ERROR", "cannot allocate worker, {y} occupies {n} of {m}"), ("WARN", "blocked by transaction of {y} running for {n} s"),
                   ("WARN", "{p}% of read units consumed by {y}"), ("ERROR", "remaining quota 0, {y} took {n} of {m} calls"), ("WARN", "{y} opened {n} cursors and did not close them"),
                   ("WARN", "slowlog: {n} of the last {m} heavy commands came from {y}"), ("ERROR", "no space left, {p}% of the volume is taken up by files of {y}")])
FEEL = dict(open=[("ERROR", "{x} timed out after {n} ms"), ("ERROR", "could not get a connection to {x}"), ("WARN", "retrying {x}, attempt 3")],
            held=[("ERROR", "request to {x} exceeded its deadline"), ("ERROR", "{x}: no answer within {n} ms"), ("ERROR", "giving up on {x} after 4 tries")])
VAGUE = dict(open=[("ERROR", "upstream request failed with 503"), ("ERROR", "request aborted, 5xx returned to the client")], held=[("ERROR", "failed to render page: dependency unavailable"), ("ERROR", "circuit open, answering 503")])
BELOW = dict(open=[("WARN", "checkpoint took {n} s, writes are stalled"), ("ERROR", "replica lost contact with the primary"), ("WARN", "evicting keys, maxmemory reached"), ("WARN", "long GC pause of {n} ms"),
                   ("ERROR", "corrupt page in block {n}"), ("WARN", "leader election started, partition offline")],
             held=[("WARN", "fsync is slow, {n} ms"), ("ERROR", "certificate expired"), ("WARN", "entering read-only mode"), ("WARN", "compaction falls behind, {n} pending"), ("ERROR", "segment {n} unreadable"), ("WARN", "node left the quorum")])
CALM = [("INFO", "GET /{a} 200 in {n} ms"), ("INFO", "handled {n} messages"), ("INFO", "cache refreshed, {n} entries"), ("DEBUG", "tick")]
KINDS = ["taker known", "taker unknown", "taker, lines only", "below first", "below, lines only", "two", "healthy, busy client named"]
def make(out, kind, which, seed):
    r = random.Random(f"{kind}{which}{seed}"); s = r.choice(SHOPS); out = Path(out); out.mkdir(parents=True, exist_ok=True); lines, readings = [], []
    few = "lines only" in kind; front, mids, lows = s["front"], r.sample(s["mid"], 3), r.sample(s["low"], 3); x, y = lows[0], r.choice(s["ext"] if "unknown" in kind or "client" in kind else s["extra"])
    fill = lambda t, **k: t.format(**({c: r.randint(20, 900) for c in "nm"} | dict(k=r.randint(3, 40), p=r.randint(61, 96), a=r.choice(["cart", "item", "status"]), x=x, y=y) | k))
    say = lambda at, who, line, **k: lines.append(dict(ts=(T0 + timedelta(seconds=at)).strftime("%Y-%m-%dT%H:%M:%SZ"), service=who, level=line[0], message=fill(line[1], **k)))
    services = [front, *mids, *lows] + ([y] if y in s["extra"] else [])
    start, end = 3600, 4500
    for who in services:
        for at in range(0, end, 300 if few else 40):
            if r.random() < .8: say(at + r.uniform(0, 30), who, r.choice(CALM))
    truth, second = None, None
    def trouble(low, users, own, first=0):
        for i in range(r.randint(3, 6) if few else r.randint(12, 25)): say(start + first + i * r.uniform(15, 35), low, own)
        for u in users:
            f, v = r.choice(FEEL[which]), r.choice(VAGUE[which])
            for i in range(r.randint(3, 6) if few else r.randint(30, 60)): say(start + first + 20 + i * r.uniform(5, 14), u, f if r.random() < .55 else v, x=low)
        f = r.choice(VAGUE[which])
        for i in range(r.randint(3, 6) if few else r.randint(30, 60)): say(start + first + 40 + i * r.uniform(5, 14), front, f)
    if kind.startswith("taker"): trouble(x, mids[:2], r.choice(TAKER[which])); truth = [y]
    elif kind.startswith("below"): trouble(x, mids[:2], r.choice(BELOW[which])); truth = [x]
    elif kind == "two":
        a, b = r.sample(BELOW[which], 2); trouble(lows[0], mids[:1], a); trouble(lows[1], mids[1:2], b, r.randint(0, 120)); truth = lows[:2]
    else:
        for at in range(0, end, 90): say(at, x, ("INFO", r.choice(["{n} of {m} connections in use, most by {y}", "{y} read {n} rows"])))
        truth = []
    if not few:
        for who in services:
            cpu, lat, err, req = r.uniform(.1, .5), r.uniform(20, 120), r.uniform(0, .5), r.uniform(20, 300)
            ill = who in (x, *(lows[1:2] if kind == "two" else ())) and truth; hit = who in (*mids[:2], front) and truth
            for at in range(0, end, 60):
                on = at >= start and truth; k = lambda a: r.gauss(1, .06) * a
                row = dict(cpu=k(cpu) * (r.choice([1, 1.6]) if on and ill else 1), latency_ms=k(lat) * (r.uniform(4, 7) if on and (ill or hit) else 1), errors_per_s=k(err) + (r.uniform(3, 9) if on and (hit or ill) else 0), requests_per_s=k(req) * (3 if on and who == y else 1))
                readings += [((T0 + timedelta(seconds=at)).strftime("%Y-%m-%dT%H:%M:%SZ"), who, m, round(v, 4)) for m, v in row.items()]
    lines.sort(key=lambda l: l["ts"])
    (out / "logs.jsonl").write_text("\n".join(map(json.dumps, lines)) + "\n")
    if readings: (out / "metrics.csv").write_text("time,service,metric,value\n" + "\n".join(",".join(map(str, l)) for l in readings) + "\n")
    at = (T0 + timedelta(seconds=start + 240)).strftime("%Y-%m-%dT%H:%M:%SZ")
    (out / "alert.json").write_text(json.dumps(dict(id=f"INC-{seed}", service=front, title="error rate above 5%" if truth else "synthetic check slow", fired_at=at, started_at=(T0 + timedelta(seconds=start)).strftime("%Y-%m-%dT%H:%M:%SZ"))))
    return truth
def one(a):
    code, kind, which, seed = a
    if code not in sys.path: sys.path.insert(0, code)
    from ingest.anything import read_any
    from secant_court.court import investigate
    with tempfile.TemporaryDirectory() as d:
        truth = make(d + "/i", kind, which, seed)
        try: read_any(Path(d + "/i"), Path(d + "/o")); p = investigate(d + "/o")
        except Exception as e: return kind, seed, truth, f"error {type(e).__name__} {e}"[:90], None, False, 0
    root = (p["root"] or "").partition(":")[2]; also = [k.partition(":")[2] for k in (*p["others_confirmed"], *(p.get("others_plausible") or []))]
    listed = " ".join(map(str, p.get("closure") or [])) + json.dumps(p.get("confidence_caps") or []) + json.dumps(p.get("missing_evidence") or [])
    if kind == "two": ok = root in truth and any(t in also for t in truth if t != root)
    else: ok = root == truth[0] if truth else not root
    return kind, seed, truth, root, p["band"], ok, also
if __name__ == "__main__":
    code, which, first, n = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); kinds = [k for k in KINDS if len(sys.argv) < 6 or sys.argv[5] in k]
    with ProcessPoolExecutor(4) as ex: got = list(ex.map(one, [(code, k, which, first + i) for k in kinds for i in range(n)]))
    g = defaultdict(list)
    for x in got: g[x[0]].append(x)
    for k, v in g.items(): print(f"{k:28s} right {sum(x[5] for x in v)} of {len(v)}  sure and wrong {sum(not x[5] and x[4] not in ('LOW', None) for x in v)}  named {dict(Counter('truth' if x[3] in x[2] else x[3] or 'nobody' for x in v))}")
    if len(sys.argv) > 6:
        for x in got: print(*x)
