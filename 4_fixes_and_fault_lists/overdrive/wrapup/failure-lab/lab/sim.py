"""A small request simulator for service outages. Written for this lab; it shares no code with Secant or with its breaking kit.

A system is drawn from a seed: an edge, services that call each other, stores, a cache, a broker with a worker, an outside partner, a name
resolver and a nightly batch. Requests are played one by one. Load, waiting, time limits, retries and full worker pools come out of the
play itself, so faults can add up to more than their sum. Everything is repeatable: same seed, same case.
"""
from __future__ import annotations

import math
import random
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone

BIN = 30.0
WARM, BEFORE, AFTER = 10, 90, 44  # steps of 30 s: 5 min unseen warm-up, 45 min before the fault, 22 min after

MIDS = ("orders basket pricing catalog shipping invoices accounts search quotes returns loyalty stock routing tariffs claims parcels labels "
        "customs pickup slots depots reviews coupons billing notices ledgerline fleet tracking profiles media consent exports wallet "
        "messages dispatch scoring geocode partners receipts insurance gifting bookings").split()
EDGES = ["edge", "storefront", "public-api", "gateway", "web"]
STORES = ["db", "store", "pg", "records"]


@dataclass
class Svc:
    name: str
    role: str
    base: float
    calls: list = field(default_factory=list)  # (name, chance, critical)
    retries: int = 0
    limit: float = 1.5
    load: float = 0.4
    traced: bool = True
    zone: str = "a"
    mem: float = 3e8


class System:
    def __init__(self, seed: int, mids: int = 7, traced_stores: bool | None = None):
        r = self.rng = random.Random(f"system-{seed}")
        self.seed, self.s = seed, {}
        names = r.sample(MIDS, mids + 2)
        self.edge = r.choice(EDGES)
        self.mids = names[:mids]
        self.identity = r.choice(["identity", "auth", "sessions", "tokens"])
        self.resolver = r.choice(["resolver", "coredns", "names"])
        self.broker = r.choice(["events", "queue", "bus"])
        self.worker = names[mids] + "-worker"
        self.partner = r.choice(["cardlink", "mapgrid", "postbridge", "fxfeed", "smsroute"])
        self.batch = names[mids + 1] + r.choice(["-nightly", "-export", "-reindex"])
        self.cache = r.choice(["cache", "hot-cache", "kv"])
        traced = r.random() < 0.5 if traced_stores is None else traced_stores
        self.traced_stores = traced
        add = lambda n, role, base, **k: self.s.setdefault(n, Svc(n, role, base, load=r.uniform(0.25, 0.5), zone=r.choice("ab"), mem=r.uniform(1.5e8, 9e8), **k))
        add(self.edge, "edge", 0.006)
        for m in self.mids:
            add(m, "svc", r.uniform(0.010, 0.040))
        add(self.identity, "identity", 0.008)
        add(self.broker, "broker", 0.004, traced=traced)
        add(self.cache, "cache", 0.0015, traced=traced)
        add(self.worker, "worker", 0.03)
        add(self.partner, "external", r.uniform(0.05, 0.09), traced=False)
        self.stores = []
        for m in r.sample(self.mids, max(2, mids * 2 // 3)):
            n = add(f"{m}-{r.choice(STORES)}", "store", r.uniform(0.004, 0.012), traced=traced).name
            self.stores.append(n)
            self.s[m].calls.append((n, 1.0, True))
        top = self.mids[: max(2, mids // 2)]
        self.s[self.edge].calls = [(self.identity, 0.8, True)] + [(m, 0.6, True) for m in top]
        for i, m in enumerate(self.mids):
            later = self.mids[i + 1:]
            for c in r.sample(later, min(len(later), r.choice([1, 1, 2]))):
                self.s[m].calls.append((c, 0.7, r.random() < 0.8))
        reached = {c for m in (self.edge, *self.mids) for c, _, _ in self.s[m].calls}
        for i, m in enumerate(self.mids):
            if m not in reached:
                self.s[self.mids[r.randrange(0, i)] if i else self.edge].calls.append((m, 0.7, True))
        self.mids_ = r.sample(self.mids, len(self.mids))
        owns = [m for m in self.mids_ if any(self.s[c].role == "store" for c, _, _ in self.s[m].calls)]
        i = self.mids_.index(owns[0])
        self.mids_[2], self.mids_[i] = self.mids_[i], self.mids_[2]  # the service with the cache also has a store behind it
        self.s[self.mids_[0]].calls.append((self.partner, 0.6, True))
        self.s[self.mids_[1]].calls.append((self.broker, 0.5, False))
        self.s[self.mids_[2]].calls.insert(0, (self.cache, 1.0, False))
        self.s[self.mids_[0]].calls.append((self.identity, 0.3, True))
        shared = r.choice(self.stores)
        self.shared = shared
        for m in r.sample(self.mids, 2):
            if shared not in [c for c, _, _ in self.s[m].calls]:
                self.s[m].calls.append((shared, 0.6, True))
        self.s[self.worker].calls = [(r.choice(self.stores), 1.0, True)]
        self.link = r.choice(["zone-link", "crosszone", "wan"])
        self.machine = f"{r.choice(['machine', 'host', 'node'])}-{r.randint(2, 19):02d}"
        self.quiet = {self.resolver: "dns", self.batch: "batch", self.link: "link", self.machine: "machine"}  # they write logs and readings but take no requests

    def callers(self, n: str) -> list[str]:
        return sorted(s.name for s in self.s.values() if any(c == n for c, _, _ in s.calls))

    def above(self, n: str) -> set[str]:
        out, todo = set(), [n]
        while todo:
            for c in self.callers(todo.pop()):
                if c not in out:
                    out.add(c)
                    todo.append(c)
        return out

    def owner(self, store: str) -> str:
        return store.rsplit("-", 1)[0]


@dataclass
class Fault:
    kind: str
    node: str
    accept: list = field(default_factory=list)  # other names for the same cause
    mult: dict = field(default_factory=dict)    # own time times x
    add: dict = field(default_factory=dict)     # own time plus seconds
    fail: dict = field(default_factory=dict)    # node: (chance, code, reason)
    down: dict = field(default_factory=dict)    # node: chance that nobody answers the door
    hang: dict = field(default_factory=dict)    # node: chance that the answer never comes
    edges: dict = field(default_factory=dict)   # (caller or *, node): (chance, how, reason); how: fast, timeout
    load: dict = field(default_factory=dict)    # node: extra load, 1.0 = its whole capacity
    workers: dict = field(default_factory=dict) # node: times its worker pool
    retries: dict = field(default_factory=dict) # node: how often it asks again
    limits: dict = field(default_factory=dict)  # node: its time limit in seconds
    miss: dict = field(default_factory=dict)    # node: share of cache answers that become an extra store call
    traffic: float = 1.0
    gauges: dict = field(default_factory=dict)  # (node, measure): (mode, x); mode: mul, set, grow (x per minute), fall
    says: list = field(default_factory=list)    # (node, level, text, lines per step, seconds after the start)
    change: dict | None = None                  # target, kind, summary, before, after, minutes before the start
    ramp: float = 0.0                           # seconds until full strength
    lasts: float | None = None
    pulse: tuple | None = None                  # (seconds on, seconds off)
    delay: float = 0.0                          # seconds after the incident's start
    why: str = ""

    def strength(self, t: float) -> float:
        t -= self.delay
        if t < 0 or (self.lasts and t > self.lasts):
            return 0.0
        if self.pulse and t % sum(self.pulse) > self.pulse[0]:
            return 0.0
        return min(1.0, (t + BIN) / self.ramp) if self.ramp else 1.0


@dataclass
class Play:
    system: System
    start: float
    spans: list
    metrics: list  # (time, node, measure, value)
    logs: list     # (time, node, level, message)
    rates: dict    # node: (errors before, errors after, p50 before, p50 after)
    clock: dict


NOISE = ["cache entry missing, read again", "slow request, still inside its limit", "retrying an idempotent request once", "connection closed by peer, reopened",
         "configuration reread, nothing changed", "client went away before the answer", "deprecated header seen"]
INFOS = ["health check answered", "request batch finished", "gc pause 12 ms", "scheduled task finished", "tls session resumed", "lease renewed"]


def play(system: System, faults: list[Fault], seed: int, start: float, rate: float = 2.4, keep: float = 0.07, busy: float = 1.0) -> Play:
    r = random.Random(f"play-{seed}")
    S, unit, expo, gauss = system.s, r.random, r.expovariate, r.gauss
    n0, c0 = None, None
    wait, full = defaultdict(float), defaultdict(float)
    spans, metrics, logs = [], [], []
    got = defaultdict(lambda: ([], [], [0, 0], [0, 0]))
    warm_n, warm_b = defaultdict(float), defaultdict(float)
    grown = defaultdict(float)
    base_gauges = {}
    names = [*S, *system.quiet]
    for n in names:
        base_gauges[n] = dict(mem=S[n].mem if n in S else r.uniform(5e7, 2e8), fds=r.randint(60, 400), disk=r.uniform(0.35, 0.6), lag=r.uniform(0.05, 0.3), depth=r.randint(2, 15), restarts=r.randint(0, 2), hit=r.uniform(0.9, 0.97))

    for k in range(-WARM - BEFORE, AFTER):
        t0 = k * BIN
        on = [(f, x) for f in faults if (x := f.strength(t0 + BIN / 2)) > 0]
        mult, addl, load, fails, down, hang = defaultdict(lambda: 1.0), defaultdict(float), defaultdict(float), defaultdict(list), {}, {}
        edges, workers, again, limits, miss = defaultdict(list), defaultdict(lambda: 1.0), {}, {}, {}
        traffic = busy if k >= 0 else 1.0
        for f, x in on:
            for n, v in f.mult.items(): mult[n] *= 1 + (v - 1) * x
            for n, v in f.add.items(): addl[n] += v * x
            for n, v in f.load.items(): load[n] += v * x
            for n, (p, code, why) in f.fail.items(): fails[n].append((p * x, code, why))
            for n, p in f.down.items(): down[n] = max(down.get(n, 0), p * x)
            for n, p in f.hang.items(): hang[n] = max(hang.get(n, 0), p * x)
            for e, (p, how, why) in f.edges.items(): edges[e].append((p * x, how, why))
            for n, v in f.workers.items(): workers[n] *= 1 + (v - 1) * x
            [again.__setitem__(n, max(v, again.get(n, 0))) for n, v in f.retries.items()]; limits.update(f.limits); miss.update({n: v * x for n, v in f.miss.items()})
            traffic *= 1 + (f.traffic - 1) * x
        count, busy_s, errs, lat = defaultdict(int), defaultdict(float), defaultdict(int), defaultdict(list)
        lines = defaultdict(int)

        def say(n, level, text, at, cap=3):
            if n in S and S[n].role == "external":
                return
            lines[(n, text)] += 1
            if lines[(n, text)] <= cap:
                logs.append((at, n, level, text))

        def call(caller, n, at, trace, parent, kept):
            """(seconds, status, reason) as the caller sees it."""
            s = S[n]
            for key in ((caller, n), ("*", n)):
                for p, how, why in edges.get(key, ()):
                    if unit() < p:
                        if how == "timeout":
                            return limits.get(caller, S[caller].limit if caller in S else 1.5), 504, why
                        return 0.002 + expo(500), 503, why
            if n in down and unit() < down[n]:
                return 0.002 + expo(700), 503, "connection refused"
            count[n] += 1
            sid = f"{r.getrandbits(64):016x}" if kept else None
            took = s.base * math.exp(gauss(0, 0.22)) * mult[n] + addl[n] * math.exp(gauss(0, 0.15)) + (expo(1 / wait[n]) if wait[n] > 0 else 0)
            status, why = 200, ""
            if unit() < 0.0004:
                errs[n] += 1
                say(n, "WARN", "connection reset by peer", at)
                return took, 503, "connection reset by peer"
            if n in hang and unit() < hang[n]:
                busy_s[n] += 5.0
                errs[n] += 1
                return 30.0, 504, "no answer"
            if full[n] > 0 and unit() < full[n]:
                status, why = 503, "no free worker"
                say(n, "ERROR", r.choice(["request turned away, every worker is busy", "no free worker for this request"]), at)
            for p, code, reason in fails[n]:
                if status == 200 and unit() < p:
                    status, why = code, reason
                    say(n, "ERROR", reason, at)
            if status == 200:
                kids = list(s.calls)
                if n in miss:
                    pass
                for c, chance, critical in kids:
                    if chance < 1 and unit() > chance:
                        continue
                    if S[c].role == "cache" and c in miss and unit() < miss[c]:
                        st = next((x for x, _, _ in s.calls if x in system.stores), None)
                        if st:
                            for _ in range(1):
                                d, _, _ = call(n, st, at + took, trace, sid, kept)
                                took += d
                    tries, limit = 1 + again.get(n, s.retries), limits.get(n, s.limit)
                    ok = False
                    for i in range(tries):
                        d, code, reason = call(n, c, at + took, trace, sid, kept)
                        if d > limit:
                            d, code, reason = limit, 504, f"timed out after {limit:g} s"
                        if kept and not S[c].traced:
                            spans.append((trace, n, at + took, d, code, f"{r.getrandbits(64):016x}", sid, c))
                        took += d
                        if code < 500 and code not in (401, 403, 429):
                            ok = True
                            break
                    if not ok:
                        say(n, "ERROR" if critical else "WARN", f"call to {c} failed: {reason}", at + took)
                        if critical:
                            status, why = 502 if code >= 500 else 500, f"{c} unavailable"
                            break
            busy_s[n] += took
            lat[n].append(took)
            errs[n] += status >= 400
            if kept and s.traced:
                spans.append((trace, n, at, took, status, sid, parent, None))
            return took, status, why

        wave = 1 + 0.08 * math.sin(k / 23 + seed % 7)
        for root, part in ((system.edge, 1.0), (system.worker, 0.25)):
            for _ in range(max(0, int(gauss(rate * BIN * wave * traffic * part, 3)))):
                at = t0 + unit() * BIN
                kept = k >= -BEFORE and unit() < keep
                call("*", root, at, f"{r.getrandbits(128):032x}", None, kept)
        if k < -BEFORE:
            for n in S:
                warm_n[n] += count[n] / WARM
                warm_b[n] += busy_s[n] / WARM
            if k == -BEFORE - 1:
                n0, c0 = dict(warm_n), dict(warm_b)
            continue
        for n, s in S.items():
            use = s.load * (count[n] / max(n0[n], 1)) + load[n]
            crowd = busy_s[n] / max(c0[n], 1e-6) / (7.0 * workers[n])
            wait[n] = s.base * min(60.0, max(0.0, use - 0.75) / max(0.02, 1 - use) * 3) if use > 0.75 else 0.0
            full[n] = max(0.0, 1 - 1 / use if use > 1 else 0.0, min(0.85, 1 - 1 / crowd) if crowd > 1 else 0.0)
            if use > 1 or crowd > 1:
                wait[n] = max(wait[n], s.base * 8)
            q = sorted(lat[n])
            b = base_gauges[n]
            row = dict(workload=float(count[n]), error=float(errs[n]), cpu=min(1.0, use * r.uniform(0.94, 1.06)), mem=b["mem"] * r.uniform(0.985, 1.015),
                       connection=max(1.0, 4 + 20 * busy_s[n] / BIN), fds=b["fds"] * r.uniform(0.97, 1.03), restarts=float(b["restarts"]))
            if q:
                row.update(latency_50=q[len(q) // 2], latency_90=q[int(len(q) * 0.9)])
            if s.role in ("store", "broker"):
                row["disk_used_ratio"] = b["disk"] + 0.00002 * k
            if s.role == "store":
                row["replica_lag"] = b["lag"] * r.uniform(0.8, 1.25)
            if s.role == "broker":
                row["queue_depth"] = b["depth"] * r.uniform(0.6, 1.5)
            if s.role == "cache":
                row["hit_ratio"] = b["hit"] * r.uniform(0.99, 1.01)
            if s.role != "external":  # an outside party gives no readings
                _emit(metrics, row, n, t0 + BIN, on, grown, t0)
            g = got[n]
            i = 0 if k < 0 else 1
            g[i].extend(q)
            g[2 + i][0] += errs[n]
            g[2 + i][1] += count[n]
        for n, role in system.quiet.items():
            b = base_gauges[n]
            row = dict(cpu=r.uniform(0.04, 0.08), mem=b["mem"] * r.uniform(0.985, 1.015), workload=float(r.randint(180, 220)) if role == "dns" else 0.0)
            if role == "link":
                row = dict(packet_loss=r.uniform(0.0001, 0.0009), throughput=r.uniform(0.9, 1.1) * 4e7)
            if role == "machine":
                row["disk_used_ratio"] = b["disk"]
            _emit(metrics, row, n, t0 + BIN, on, grown, t0)
        for f, x in on:
            for n, level, text, per, after in f.says:
                if t0 - f.delay >= after:
                    m = per * x
                    for _ in range(int(m) + (unit() < m % 1)):
                        logs.append((t0 + unit() * BIN, n, level, text))
        for n in names:
            if n in S and S[n].role == "external":
                continue
            if unit() < 0.10:
                logs.append((t0 + unit() * BIN, n, "WARN", r.choice(NOISE)))
            if unit() < 0.35:
                logs.append((t0 + unit() * BIN, n, "INFO", r.choice(INFOS)))
    med = lambda q: sorted(q)[len(q) // 2] if q else 0.0
    rates = {n: (g[2][0] / max(1, g[2][1]), g[3][0] / max(1, g[3][1]), med(g[0]), med(g[1])) for n, g in got.items()}
    logs.sort()
    return Play(system, start, spans, metrics, logs, rates, {})


def _emit(metrics, row, n, at, on, grown, t0):
    for f, x in on:
        for (m, measure), (mode, v) in f.gauges.items():
            if m != n:
                continue
            mins = max(0.0, (t0 - f.delay + BIN) / 60)
            if mode == "mul": row[measure] = row.get(measure, 1.0) * (1 + (v - 1) * x)
            elif mode == "set": row[measure] = v
            elif mode == "add": row[measure] = row.get(measure, 0.0) + v * x
            elif mode == "grow": row[measure] = row.get(measure, 0.0) * (1 + v * mins)
            elif mode == "rise": row[measure] = row.get(measure, 0.0) + v * mins
            elif mode == "saw": row[measure] = row.get(measure, 1.0) * (1 + v * (mins % 6) / 6)
    for measure, v in row.items():
        metrics.append((at, n, measure, v))


def iso(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
