"""Outages drawn by a program: systems of 4 to 40 services in five shapes, request by request, with one fault, two, or none, and with the
confusing things that real evidence holds: noisy neighbours, services that always fail a little, busy hours, restarts of healthy victims, missing measures.

Every number is drawn, none is measured. So these are for learning only and no score is ever given on them. The faults leave out the 16 kinds that are kept
for choosing and the six of the final test (SPLIT.md), and no published outage is rebuilt here."""
from __future__ import annotations

import random
from collections import defaultdict
from math import exp, log

from data import Outage
from secant_court.paths import Span

WORDS = ("alpha amber apex arbor atlas basin birch bolt brook canyon cedar cinder cobalt comet coral crest delta drift dune ember falcon fern fjord flint forge frost garnet glade grove hazel heron indigo iris jade kelp lagoon larch lark lotus maple marsh mesa mint mist "
         "moss nectar oak onyx opal orchid osprey pearl pine plume quartz quill raven reef ridge river robin rowan sable sage slate sorrel spruce storm summit tidal timber topaz trout tulip umber vale violet walnut willow wren zephyr "
         "user order item price stock mail chat post feed file image video event task job note rate plan team site card bank loan claim visit route fleet meter badge").split()
TAILS = ("", "", "", "-service", "service", "-svc", "-api", "-server", "_app", "-prod")
CALL_ERRORS = ("{o} answered {s}: {w}", "call to {o} failed: {w}", "GET http://{o}/v1 returned {s}", "upstream {o} error {s} ({w})", "rpc error: code = Unavailable desc = {w}, target {o}", "could not reach {o}: {w}", "request to {o} timed out", "dependency failure: {w}", "500 Internal Server Error", "Exception while calling remote service")
OWN_ERRORS = ("NullPointerException at Handler.java:{n}", "TypeError: cannot read property of undefined", "KeyError: 'total'", "assertion failed in worker {n}", "panic: index out of range [{n}]", "database error: relation does not exist", "invalid state in session {n}", "unhandled exception in request {n}", "ValueError: bad literal")
CALM = ("request done in {n} ms", "GET /health 200", "cache hit ratio 0.{n}", "processed batch {n}", "session {n} opened", "flushed {n} entries")
WARN = ("slow query took {n} ms", "retrying", "cache entry missing, read again", "pool nearly full")
FAULTS = ("works harder", "leaks memory", "slow", "turns away", "bug", "wrong key", "down", "slow wire", "lost packets", "locked", "crashes", "wrong address", "impatient", "disk full", "one at a time", "asks again", "empty reply", "hangs",
          "late reply", "slow writes", "by turns", "pauses", "creeps", "asks everything twice", "new connections", "slow lookup", "leaks threads", "disk busy", "sockets run out", "bad release", "schema gone")


# Round 2 (seeds from 200,000): what TeaStore showed in round 1. A service that comes back too small or keeps being killed and goes quiet while its callers carry on, a registry
# that gets busy when others give no answer, stores that only their callers see, processor time held back, and restarts and held-back time that mean nothing.
SECOND = FAULTS + ("too small",) * 6 + ("killed again",) * 4 + ("held back",) * 5
IN_STORES = ("slow", "locked", "held back", "held back", "works harder", "slow writes", "down", "too small", "killed again", "disk busy", "one at a time")


def system(r: random.Random) -> dict:
    n = min(40, max(4, round(exp(r.uniform(log(4), log(34))))))
    tail = r.choice(TAILS)
    names = [w + (tail if r.random() < 0.85 else "") for w in r.sample(WORDS, n)]
    shape, calls = r.choice(("layers", "layers", "tree", "chain", "hub", "wide")), {i: [] for i in range(n)}
    if shape == "chain":
        for i in range(n - 1):
            calls[i].append(i + 1)
            if r.random() < 0.25 and i + 2 < n:
                calls[i].append(r.randrange(i + 2, n))
    elif shape == "tree":
        for i in range(1, n):
            calls[r.randrange(max(0, (i - 1) // 3), max(1, (i + 1) // 2)) if i > 1 else 0].append(i)
    elif shape == "hub":
        hub = min(1 + r.randrange(2), n - 1)
        for i in range(1, n):
            (calls[0] if i == hub or r.random() < 0.3 else calls[hub] if i > hub else calls[0]).append(i)
        for i in range(1, n - 1):
            if r.random() < 0.3:
                calls[i].append(n - 1)
    elif shape == "wide":
        for i in range(1, n):
            calls[0 if i < n * 0.6 or n < 5 else r.randrange(1, max(2, int(n * 0.6)))].append(i)
    else:
        depth = sorted(r.randint(1, r.choice((2, 3, 4, 5))) for _ in range(n - 1))
        depth = [0, *depth]
        for i in range(n):
            deeper = [j for j in range(n) if depth[j] > depth[i]]
            if deeper and (i == 0 or r.random() < 0.85):
                calls[i] += r.sample(deeper[:max(4, len(deeper) // 2)], min(len(deeper[:max(4, len(deeper) // 2)]), r.choice((1, 1, 2, 2, 3))))
        for j in range(1, n):
            if not any(j in c for c in calls.values()):
                calls[r.choice([i for i in range(n) if depth[i] < depth[j]])].append(j)
    calls = {i: [(j, r.choice((1, 1, 1, 0.7, 0.4, 0.15)), r.choice((1, 1, 1, 2, 3)), r.choice((0.5, 1, 2, 5))) for j in dict.fromkeys(c) if j > i] for i, c in calls.items()}
    leaf = [i for i in range(n) if not calls[i]]
    return dict(names=names, calls=calls, leaf=leaf, stores=[i for i in leaf if r.random() < 0.6] or leaf[:1], work=[exp(r.gauss(log(r.choice((0.003, 0.01, 0.03))), 0.7)) for _ in range(n)], wobble=[r.choice((0.15, 0.3, 0.6)) for _ in range(n)],
                passes=[i == 0 or r.random() < 0.75 for i in range(n)], everyday=[r.choice((0, 0, 0, 0.002, 0.01, 0.05)) for _ in range(n)], says=[r.sample(CALL_ERRORS, 2) for _ in range(n)], own=[r.choice(OWN_ERRORS) for _ in range(n)],
                shy=[r.random() < 0.15 for _ in range(n)], parallel=[r.random() < 0.2 for _ in range(n)], parents=r.random() < 0.6)


def reach(s: dict) -> list[float]:
    seen = [0.0] * len(s["names"])
    seen[0] = 1.0
    for i in range(len(seen)):
        for j, share, _, _ in s["calls"][i]:
            seen[j] += seen[i] * share
    return seen


def pick(s: dict, r: random.Random, kind: str, seen: list[float], not_at: int | None = None) -> dict | None:
    n = len(s["names"])
    fits = [i for i in range(0 if n < 6 else 1, n) if seen[i] > 0.08 and i != not_at]
    if kind in ("wrong key", "wrong address", "impatient", "asks again", "asks everything twice", "new connections", "slow lookup"):
        fits = [i for i in fits if s["calls"][i]] or ([0] if s["calls"][0] and not_at != 0 else [])
    if kind in ("locked", "disk full", "slow writes", "schema gone"):
        fits = [i for i in fits if i in s["stores"]]
    if not fits:
        return None
    at = r.choice(fits)
    other = max(s["calls"][at], key=lambda c: c[1])[0] if s["calls"][at] else None
    return dict(kind=kind, at=at, other=other, size=r.choice((0.15, 0.35, 0.6, 1.0)) * r.uniform(0.7, 1.3), add=exp(r.uniform(log(0.03), log(1.5))), rises=r.choice(("at once", "at once", "at once", "slowly", "by turns", "late")), cycle=r.uniform(0.05, 0.2), when=r.uniform(0.05, 0.35))


class World:
    def __init__(self, s: dict, faults: list[dict], r: random.Random, since: float, span: float):
        self.s, self.r, self.since, self.span = s, r, since, span
        self.at, self.spans, self.events, self.free = defaultdict(list), [], [], defaultdict(float)
        for f in faults:
            self.at[f["at"]].append(f)
        self.took, self.lines, self.count = defaultdict(list), defaultdict(int), 0

    def strength(self, f: dict, t: float) -> float:
        """How much of the fault is on at this moment, from 0 to 1."""
        part = (t - self.since) / self.span
        if part < 0:
            return 0.0
        if f["rises"] == "slowly" or f["kind"] in ("creeps", "leaks memory", "leaks threads"):
            return min(1.0, part * 1.6)
        if f["rises"] == "late":
            return float(part >= f["when"])
        if f["rises"] == "by turns" or f["kind"] in ("by turns", "pauses"):
            return float((part / f["cycle"]) % 2 < 1)
        return 1.0

    def write(self, t: float, i: int, level: str, text: str) -> None:
        self.lines[t, i, level, text] += 1

    def ask(self, i: int, t: float, trace: str | None, parent: str, deep: int = 0, budget: list | None = None) -> tuple[float, int]:
        """One request at service i from moment t: when it answers, and with what status. Status 0 stands for an answer that never came."""
        s, r, start, status = self.s, self.r, t, 200
        budget = budget if budget is not None else [260]
        budget[0] -= 1
        found = [(f, k) for f in self.at.get(i, ()) if (k := self.strength(f, t)) > 0]
        kinds = {f["kind"]: (f, k) for f, k in found}
        if "too small" in kinds or "killed again" in kinds:  # the caller hears nothing; this service never writes the request down
            f, _ = kinds.get("too small") or kinds["killed again"]
            up = "too small" in kinds or ((t - self.since) / self.span / f["cycle"]) % 1 < 0.35
            if not up or r.random() < 0.82 + 0.18 * min(1.0, f["size"]):
                return t + (0.002 if r.random() < f.get("quick", 0.8) else 1.0), 0
        if "down" in kinds or ("by turns" in kinds) or ("crashes" in kinds and r.random() < 0.25 * kinds["crashes"][0]["size"] + 0.1):
            return t + (0.002 if r.random() < 0.8 else 1.0), 0
        self.count += 1
        me = f"{trace}-{self.count}" if trace else ""
        work = s["work"][i] * exp(r.gauss(0, s["wobble"][i]))
        own, late = None, 0.0
        for kind, (f, k) in kinds.items():
            z, add = f["size"], f["add"]
            if kind == "works harder":
                work *= 1 + 12 * z * k
            elif kind in ("slow", "disk busy", "leaks threads", "creeps"):
                work += add * k * r.uniform(0.7, 1.3) * (1 if kind != "leaks threads" else 0.3)
            elif kind == "held back":  # runs for a part of every tenth of a second only
                work = work / f["runs"] + r.random() * 0.1 * (1 - f["runs"])
            elif kind == "too small":
                work *= f.get("weak", 1)
            elif kind == "leaks memory":
                work *= 1 + (1.5 * z * k if k > 0.7 else 0)
            elif kind in ("slow writes", "locked"):
                work += add * r.random() * 2 if r.random() < 0.5 or kind == "locked" else 0
            elif kind == "pauses":
                work += add * r.random()
            elif kind == "hangs" and r.random() < 0.4 * z:
                work += 6.0
            elif kind == "one at a time":
                wait = max(0.0, self.free[i] - t)
                self.free[i] = max(t, self.free[i]) + work + add * 0.1
                work += min(wait, 3.0) + add * 0.1
            elif kind in ("slow wire", "late reply"):
                late += add * r.uniform(0.7, 1.3) * k
            elif kind == "lost packets" and r.random() < 0.5 * z:
                late += r.choice((0.2, 0.4, 1.2))
            elif kind == "turns away" and r.random() < min(0.95, z):
                own = (429, "too many requests")
            elif kind in ("bug", "bad release") and r.random() < min(1.0, z) * k:
                own = (500, s["own"][i])
            elif kind in ("disk full", "schema gone") and r.random() < 0.6:
                own = (500, "database or disk is full" if kind == "disk full" else "column does not exist")
            elif kind == "sockets run out" and r.random() < min(0.95, z):
                own = (503, "cannot assign requested address")
        t += work
        if own is None and r.random() < s["everyday"][i]:
            own = (500, r.choice(("unexpected end of stream", "transient failure")))
        if own:
            status = own[0]
            if not s["shy"][i]:
                self.write(start, i, "ERROR", own[1].replace("{n}", str(r.randrange(999))))
        else:
            again = 2 if "asks everything twice" in kinds else 1
            began = t
            ends = []
            for other, share, tries, patience in s["calls"][i] * again:
                if pages := s.get("pages"):
                    share = min(1.0, share * pages["tilt"].get((i, other, pages["now"]), 1))
                if r.random() >= share or budget[0] <= 0 or deep > 14:
                    continue
                t0 = began if s["parallel"][i] else t
                if "slow lookup" in kinds or "new connections" in kinds:
                    t0 += kinds.get("slow lookup", kinds.get("new connections"))[0]["add"] * (1 if "slow lookup" in kinds else 0.1)
                code = 0
                for attempt in range(tries):
                    if "wrong address" in kinds and kinds["wrong address"][0]["other"] == other:
                        done, code, why = t0 + 0.003, 0, "connection refused"
                    elif "wrong key" in kinds and kinds["wrong key"][0]["other"] == other:
                        done, code, why = t0 + s["work"][other] * 0.5, 403, "permission denied"
                        self.took[other].append((t0, s["work"][other] * 0.5, 1, 1))
                        if trace:
                            self.spans.append((trace, other, t0, s["work"][other] * 0.5, 403, f"{me}d{attempt}{other}", me))
                        if not s["shy"][other]:
                            self.write(t0, other, r.choice(("ERROR", "WARN")), "permission denied for this key")
                    else:
                        for _ in range(4 if "asks again" in kinds else 1):
                            done, code = self.ask(other, t0, trace, me, deep + 1, budget)
                            t0 = done if "asks again" in kinds else t0
                        why = "deadline exceeded" if code == 0 else "internal error"
                        limit = 0.01 if "impatient" in kinds and kinds["impatient"][0]["other"] == other else patience
                        if done - t0 > limit:
                            done, code, why = t0 + limit, 0, "timeout"
                        if code == 200 and any(f["kind"] == "empty reply" and self.strength(f, t0) for f in self.at.get(other, ())):
                            code, why = 500, "unexpected empty body"
                    t0 = done
                    if code == 0 and s.get("registry") is not None and r.random() < s["looks_up"]:  # where does it live now?
                        t0, _ = self.ask(s["registry"], t0, trace, me, deep + 1, budget)
                    if code == 200:
                        break
                    if attempt + 1 < tries:
                        t0 += 0.03 * 2 ** attempt
                t = max(t, t0)
                ends.append(t0)
                if code != 200:
                    text = r.choice(s["says"][i]).format(o=s["names"][other], s=code or 504, w=why)
                    if not s["shy"][i]:
                        self.write(t0, i, "ERROR" if s["passes"][i] else "WARN", text)
                    if s["passes"][i]:
                        status = 502 if code == 0 or code >= 500 else 500
                        break
        took = t - start
        self.took[i].append((start, took, int(status >= 400), work))
        if trace:
            self.spans.append((trace, i, start, took, status, me, parent))
        if r.random() < 0.05:
            self.write(start, i, "INFO", r.choice(CALM).replace("{n}", str(r.randrange(99))))
        elif r.random() < 0.004:
            self.write(start, i, "WARN", r.choice(WARN).replace("{n}", str(r.randrange(999))))
        return t + late, status


def outage(seed: int) -> Outage:
    r = random.Random(f"drawn outage {seed}")
    s = system(r)
    second = seed >= 200_000
    if second:
        n = len(s["names"])
        s["hidden"] = {i for i in s["stores"] if r.random() < 0.85} if r.random() < 0.4 and n > 4 else set()
        if r.random() < 0.4:  # one more service that nobody asks until something gives no answer
            s["registry"], s["looks_up"] = n, r.choice((0.3, 0.9, 1.0))
            s["names"].append(r.choice([w for w in WORDS if w not in s["names"]]))
            s["calls"][n] = []
            for k, v in dict(work=0.002, wobble=0.3, passes=False, everyday=0, says=CALL_ERRORS[:2], own=OWN_ERRORS[0], shy=True, parallel=False).items():
                s[k].append(v)
    pages = None
    if seed >= 300_000 and r.random() < 0.75:  # people open pages of several sorts, each asks other services, and the mix is never quite the same twice
        sorts = r.choice((2, 3, 5))
        tilt = {(i, c[0], k): r.choice((0, 0.3, 1, 1, 2, 3)) for i in s["calls"] for c in s["calls"][i] for k in range(sorts)}
        base = [r.uniform(0.3, 1.5) for _ in range(sorts)]
        size = r.choice((0.05, 0.15, 0.35))
        pages = dict(sorts=sorts, tilt=tilt, mixes=[[b * exp(r.gauss(0, size)) for b in base] for _ in range(12)], now=0)
        s["pages"] = pages
    names, n, seen = s["names"], len(s["names"]), reach(s)
    x = r.random()
    count = (0 if x < (0.26 if seed < 300_000 else 0.4) else 2 if x < (0.35 if seed < 300_000 else 0.46) else 1) if second else 0 if x < 0.16 else 2 if x < 0.28 else 1
    faults = []
    for _ in range(count):
        for _ in range(20):
            f = pick(s, r, r.choice(SECOND if second else FAULTS), seen, faults[0]["at"] if faults else None)
            if f and second:
                if s["hidden"] and not faults and r.random() < 0.6 and (at := [i for i in s["hidden"] if seen[i] > 0.08]):
                    f |= dict(kind=r.choice(IN_STORES), at=r.choice(sorted(at)), other=None)
                f |= dict(runs=r.uniform(0.03, 0.35), quick=r.choice((0.0, 0.8, 1.0)), weak=r.choice((1, 1, 3, 20)), heat=exp(r.uniform(log(0.2), log(12))), lighter=r.uniform(0.25, 1.0))
                if f["kind"] in ("too small", "killed again") and f["rises"] == "slowly":
                    f["rises"] = "at once"
            if f:
                faults.append(f)
                break
    count = len(faults)
    tick, before, after = r.choice((1, 1, 5, 10, 15, 30, 60)), r.choice((10, 20, 30, 60, 90)), r.choice((6, 12, 20, 40))
    since, end = before * tick, (before + after) * tick
    w = World(s, faults, r, since, end - since)
    busy = r.uniform(1.25, 2.5) if r.random() < (0.35 if not count else 0.1) else 1.0
    total = min(900, max(160, int(9000 / max(sum(seen), 1))))
    traced = r.choice((0.15, 0.4, 1.0, 1.0))
    rate = total / (before + after * busy)
    for t0 in range(before + after):
        now = rate * (busy if t0 >= before else 1)
        for _ in range(int(now) + (r.random() < now % 1)):
            if pages:
                pages["now"] = r.choices(range(pages["sorts"]), pages["mixes"][t0 * 12 // (before + after)])[0]
            w.ask(0, (t0 + r.random()) * tick, f"r{w.count}" if r.random() < traced else None, "")
    scale, times = r.choice((1, 1, 5, 40)), [i * tick + tick * 0.999 for i in range(before + after)]
    kept = [m for m in ("cpu", "mem", "latency-50", "latency-90", "error", "workload", "connection", "disk", "socket") if r.random() < (0.85 if m in ("cpu", "mem", "latency-90", "error", "workload") else 0.45)] or ["cpu", "latency-90"]
    if second:
        kept += [m for m, share in (("held", 0.55), ("again", 0.35)) if r.random() < share]
        chronic = {i: r.uniform(1, 40) for i in range(n) if r.random() < 0.06}  # held back all the time, and nobody minds
    style = {"held": r.choice(("throttled", "cpu-throttled", "throttling-percent", "cfs-throttled")), "again": r.choice(("restarts", "restart-count", "oomkills")), "latency-50": r.choice(("latency-50", "response-time-50", "duration-p50")), "latency-90": r.choice(("latency-90", "latency-p99", "duration-p95")), "error": r.choice(("error", "errors", "failures")), "workload": r.choice(("workload", "requests", "rps")), "mem": r.choice(("mem", "memory", "rss"))}
    series, dead = {}, defaultdict(set)
    odd = {i: r.choice(("cpu", "mem", "disk")) for i in range(n) if r.random() < 0.06}  # moves for reasons of its own, before or after, and harms nobody
    nudged = {(i, m): 1 + r.uniform(0.04, 0.35) * r.choice((1, 1, -0.6)) for i in range(n) for m in ("cpu", "mem", "connection", "disk", "latency-50", "latency-90") if r.random() < 0.05} if seed >= 100_000 and r.random() < (0.7 if not count else 0.3) else {}  # small lasting steps that mean nothing
    restarted = {i for i in range(n) if (count or second) and r.random() < 0.03}
    for i in range(n):
        by = [[] for _ in times]
        for start, took, failed, work in w.took[i]:
            k = int(start // tick)
            if k < len(by):
                by[k].append((took, failed, work))
        mine = {f["kind"]: f for f in w.at.get(i, ())}
        idle, per, base = exp(r.gauss(log(0.02), 0.8)), exp(r.gauss(log(0.5), 0.6)), exp(r.gauss(log(2e8), 0.7))
        gone = [("down" in mine and t > since and w.strength(mine["down"], t) > 0) or ("crashes" in mine and t > since and r.random() < 0.2) for t in times]
        level = {m: [] for m in kept}
        drift, jump = 0.0, r.randrange(len(times))
        for k, t in enumerate(times):
            got, now = by[k], {f: w.strength(x, t) for f, x in mine.items()}
            drift += r.gauss(0, 0.004)
            asked = len(got)
            value = {}
            busywork = sum(g[2] if "works harder" in mine or "one at a time" not in mine else s["work"][i] for g in got)
            waits_only = any(f in mine for f in ("slow", "creeps", "slow writes", "locked", "hangs", "pauses", "disk busy"))
            cpu = idle + per * (busywork if not waits_only else asked * s["work"][i]) * 0.5 / tick
            cpu += per * 0.6 * now.get("works harder", 0) * mine.get("works harder", {}).get("size", 0) + (0.3 * per * now.get("asks again", 0)) + 0.15 * per * now.get("new connections", 0)
            value["cpu"] = cpu * exp(r.gauss(0, 0.12)) * (2.5 if odd.get(i) == "cpu" and jump <= k < jump + len(times) // 5 else 1)
            grows = now.get("leaks memory", 0) * mine.get("leaks memory", {}).get("size", 0) * 3 + now.get("leaks threads", 0) * 0.3 + 0.3 * now.get("late reply", 0)
            value["mem"] = base * exp(drift + r.gauss(0, 0.01)) * (1 + grows) * (0.6 if "crashes" in mine and gone[k - 1] else 1) * (1.6 if odd.get(i) == "mem" and k >= jump else 1)
            value["disk"] = (0.01 + 0.2 * asked / tick) * exp(r.gauss(0, 0.3)) * (1 + 8 * now.get("disk busy", 0) + 3 * now.get("slow writes", 0) + (4 if odd.get(i) == "disk" and jump <= k < jump + 5 else 0))
            waits = sorted(g[0] for g in got)
            value["socket"] = value["connection"] = 2 + sum(waits) / tick * scale + r.random() * 2 + 30 * now.get("sockets run out", 0) + 10 * now.get("new connections", 0) + 20 * now.get("leaks threads", 0)
            value["workload"], value["error"] = asked * scale / tick, sum(g[1] for g in got) * scale / tick
            value["latency-50"] = waits[len(waits) // 2] if waits else None
            value["latency-90"] = waits[min(int(len(waits) * 0.9), len(waits) - 1)] if waits else None
            if second:
                f = mine.get("too small") or mine.get("killed again")
                k_on = max(now.get("too small", 0), now.get("killed again", 0))
                if f and k_on:
                    value["cpu"] = (idle + per * 0.01) * f["heat"] * exp(r.gauss(0, 0.2))
                    value["mem"] *= f["lighter"] * (0.7 + 0.3 * min(1, (k - before) / 10))
                h = mine.get("held back")
                share = 1 - h["runs"] if h and now.get("held back") else 0.8 * (f["heat"] > 2) if f and k_on else 0
                value["held"] = 100 * share * r.uniform(0.85, 1) if share else chronic.get(i, 0) * r.uniform(0.5, 1.5) + (abs(r.gauss(0, 1.5)) if r.random() < 0.15 else 0)
                value["again"] = (1 + (k - before) // 4 if now.get("killed again") or now.get("crashes") else 1 if k_on else 0) + (1 if i in restarted and k > jump else 0)
            for m in kept:
                if k >= before and (i, m) in nudged and value[m] is not None:
                    value[m] *= nudged[i, m]
                level[m].append(None if gone[k] else value[m])
        unseen = second and i in s["hidden"]
        for m in kept:
            if unseen and m not in ("cpu", "mem", "disk", "held", "again"):
                continue
            if r.random() < 0.97:
                series[f"{names[i]}_{style.get(m, m)}"] = level[m]
        if "crashes" in mine or "bad release" in mine or i in restarted or ("leaks memory" in mine and r.random() < 0.4):
            t = since + (mine[next(iter(mine))]["when"] if mine else r.random()) * (end - since) * (0.05 if "bad release" in mine else 1)
            w.write(t, i, "INFO", f"{names[i]} started, listening on port {8000 + i}")
    levels = r.random() < 0.8
    grain = 1.0 if tick < 15 else 5.0
    joined = defaultdict(int)
    out_of_sight = s.get("hidden", ())
    for (t, i, level, text), c in w.lines.items():
        if i in out_of_sight:
            continue
        joined[(t // grain) * grain, names[i], level if levels else "", text] += c * scale if scale < 5 else c
    lines = sorted((*k, c) for k, c in joined.items() if k[0] < end)
    spans = [Span(tr, names[i], a, b, code, me if s["parents"] else "", up if s["parents"] else "") for tr, i, a, b, code, me, up in w.spans if i not in out_of_sight]
    right = [names[f["at"]] for f in faults]
    name = f"sim{seed}"
    return Outage(name, "simulated", "+".join(f["kind"] for f in faults) or ("busy" if busy > 1 else "nothing"), name, "learn", float(since), right, times, series, lines, spans, names, dict(seed=seed))
