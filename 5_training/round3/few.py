"""The few signs that WHY_REAL_FAILS.md found worth reading, for every service of an outage. Every number is held against the service's own past and against the other services of the same case,
so that a system with five-minute averages and one with readings every second look alike. No name of a service, system or measure gets in."""
from __future__ import annotations

from collections import defaultdict
from math import log, log1p

import numpy as np

import data  # noqa: F401
from secant_court.said import reports_trouble

WORDS = (("held", ("throttl", "steal", "quota", "cfs")), ("again", ("restart", "oom", "killed", "not_ready", "evict")), ("err", ("error", "fail", "refused", "timeout", "5xx", "4xx")),
         ("tail", ("latency-9", "latency-99", "p90", "p95", "p99")), ("wait", ("latency", "duration", "response", "-time", "wait", "delay", "lag", "seconds")), ("cpu", ("cpu",)), ("mem", ("mem", "heap", "rss")),
         ("load", ("workload", "load", "request", "throughput", "traffic", "rps", "qps", "count")), ("own", ("disk", "socket", "net", "pool", "connection", "session", "queue", "thread", "handle", "fd", "io")))
NAMES = ("typical delay up", "typical delay, share", "tail delay up", "tail delay, share", "added seconds, share", "errors up", "errors up, share", "errors per own request", "processor up", "processor, share", "processor down", "memory fell", "memory fell, share", "memory up", "load fell", "load fell against the rest",
         "load up", "held back", "restarts", "own readings up", "own readings, share", "own readings down", "requests fail", "requests fail, share", "fails with nobody below failing", "own time up", "own time, share", "reached less by its askers", "came from nowhere", "memory fell and load fell",
         "only its container is seen", "only its container, and it is busy or held", "lines of trouble up", "lines of trouble, share", "lines fell silent", "strongest of all signs", "how many signs lead", "has requests", "has delays", "memory stepped", "memory stepped, share", "first missing below a failing asker", "first missing, share", "silent where it is asked")
CASE = ("strongest delay", "strongest error", "strongest fall", "strongest use", "strongest line", "requests fail", "few readings after", "services")
TOP = log1p(300)


def kind_of(measure: str) -> str | None:
    m = measure.lower()
    return next((k for k, words in WORDS if any(w in m for w in words)), None)


def _z(b: list[float], a: list[float], floor: float) -> tuple[float, float, float]:
    """How many usual swings the later middle lies off (the larger of all later readings and their first half), signed; and the two middles."""
    raw_b, a = np.array(b, float), np.array(a, float)
    m = float(np.median(raw_b))
    b = raw_b
    swing = max(1.4826 * float(np.median(np.abs(b - m))), 0.05 * abs(m), floor)
    whole, early = float(np.median(a)), float(np.median(a[:max(1, (len(a) + 1) // 2)]))
    n = whole if abs(whole - m) >= abs(early - m) else early
    # a reading that jumps all the time says less when it jumps again: its largest move over windows of the same length in its own quiet past is taken into account
    w = max(1, min(len(a), len(b) // 6))
    past = 0.0
    if len(b) >= 6:
        k = len(raw_b) // w
        past = float(np.abs(np.median(raw_b[len(raw_b) - k * w:].reshape(k, w), 1) - m).max()) / swing
    z = (n - m) / swing
    # with a handful of readings a jump says less
    return z * 3 / max(3.0, past) * min(1.0, (len(b) / 8) ** 0.5) * min(1.0, (len(a) / 3) ** 0.5), m, n


def _up(z: float) -> float:
    return min(log1p(max(z, 0.0)), TOP)


def few(times, series, since, spans, lines, nodes) -> tuple[np.ndarray, np.ndarray, dict]:
    at = {n: i for i, n in enumerate(nodes)}
    raw = defaultdict(lambda: np.zeros(len(nodes)))
    after = [t >= since for t in times]
    has_load, few_after = set(), 99
    for c, values in series.items():
        n, _, measure = c.rpartition("_")
        k = kind_of(measure)
        if n not in at or k is None:
            continue
        b, a = [v for v, late in zip(values, after) if v is not None and not late], [v for v, late in zip(values, after) if v is not None and late]
        few_after = min(few_after, len(a)) if a else few_after
        i = at[n]
        if k == "load":
            has_load.add(n)
        if k in ("wait", "tail"):
            raw["has delay"][i] = 1
        if len(b) < 2 or not a:
            continue
        z, m, x = _z(b, a, 1e-3 * max(map(abs, b)) + (0.5 if k in ("err", "load", "again") else 1e-9))
        for s, on in ((k + "+", z), (k + "-", -z)):
            raw[s][i] = max(raw[s][i], on)
        if k in ("wait", "tail"):
            raw["seconds"][i] = max(raw["seconds"][i], x - m)
        if k == "mem":
            raw["mem fell"][i] = max(raw["mem fell"][i], log((m + 1e-9) / (max(x, 0) + 1e-9)) if m > 0 and z < -2 else 0)
        if k == "load":
            raw["load b"][i], raw["load a"][i] = max(raw["load b"][i], m), max(raw["load a"][i], x)
        if k == "err":
            raw["err more"][i] = max(raw["err more"][i], x - m)
    # requests
    traces, asks = defaultdict(list), defaultdict(set)
    for s in spans:
        traces[s.trace].append(s)
    n_tr, seen, bad, alone, own_t, whole_t, with_asker, reached = [0, 0], *(np.zeros((len(nodes), 2)) for _ in range(3)), defaultdict(lambda: ([], [])), defaultdict(lambda: ([], [])), np.zeros((len(nodes), 2)), np.zeros((len(nodes), 2))
    walked = []
    for found in traces.values():
        late = min(s.start for s in found) >= since
        n_tr[late] += 1
        by = {s.id: s for s in found if s.id}
        below = defaultdict(list)
        for s in found:
            up = by.get(s.parent)
            if up is not None and up is not s:
                below[id(up)].append(s)
                if up.service != s.service:
                    asks[up.service].add(s.service)
        for s in found:
            if s.service not in at:
                continue
            i, kids = at[s.service], below.get(id(s), [])
            seen[i, late] += 1
            if s.failed:
                bad[i, late] += 1
                alone[i, late] += not any(k.failed for k in kids)
            if len(own_t[i][late]) < 4000:
                own_t[i][late].append(max(s.seconds - sum(k.seconds for k in kids), 0.0) if len(kids) else s.seconds)
        walked.append((late, {s.service for s in found}))
    askers = defaultdict(set)
    for a, found in asks.items():
        for b in found:
            askers[b].add(a)
    for late, here in walked:
        for b, who in askers.items():
            if b in at and who & here:
                with_asker[at[b], late] += 1
                reached[at[b], late] += b in here
    # which usual callee is the first one missing below an asker, in the order it usually asks them
    order, count = defaultdict(lambda: defaultdict(list)), defaultdict(int)
    late_asks = []
    for found in traces.values():
        late = min(s.start for s in found) >= since
        by, below = {s.id: s for s in found if s.id}, defaultdict(list)
        for s in found:
            up_ = by.get(s.parent)
            if up_ is not None and up_ is not s and up_.service != s.service:
                below[up_.id].append(s)
        for s in found:
            kids = below.get(s.id, [])
            if late:
                late_asks.append((s, kids))
            elif kids:
                count[s.service] += 1
                for c in {k.service for k in kids}:
                    order[s.service][c].append(min(k.start for k in kids if k.service == c) - s.start)
    usual_ = {a: sorted((float(np.median(v)), c) for c, v in d.items() if len(v) >= max(3, 0.8 * count[a])) for a, d in order.items()}
    missing = np.zeros(len(nodes))
    for s, kids in late_asks:
        have = {k.service for k in kids}
        gone = next((c for _, c in usual_.get(s.service, ()) if c not in have), None)
        if gone in at and (s.failed or have):
            missing[at[gone]] += 1.0 if s.failed else 0.3
    missing = missing / max(len({s.trace for s, _ in late_asks}), 1)
    fail = (bad[:, 1] / (seen[:, 1] + 1)) - (bad[:, 0] / (seen[:, 0] + 1))
    first = alone[:, 1] / (seen[:, 1] + 1) - alone[:, 0] / (seen[:, 0] + 1)
    for i, (b, a) in own_t.items():
        if len(b) >= 3 and len(a) >= 1:
            z, m, x = _z(b, a, 1e-4)
            mean = float(np.mean(a) - np.mean(b))
            raw["own time"][i], raw["own seconds"][i] = max(z, 0), max(mean, x - m, 0)
    usual = reached[:, 0] / np.maximum(with_asker[:, 0], 1)
    now = (reached[:, 1] + 0.25) / (with_asker[:, 1] + 0.5)
    less = np.where((with_asker[:, 0] >= 3) & (with_asker[:, 1] >= 3), np.clip(np.log((usual + 0.02) / (now + 0.02)), -4, 4), 0)
    rate = np.zeros(len(nodes))
    if n_tr[0] >= 3 and n_tr[1] >= 1:
        rate = np.where(seen[:, 0] >= 3, np.log((seen[:, 0] / n_tr[0] + 0.02) / (seen[:, 1] / n_tr[1] + 0.02)), 0)
    nowhere = ((seen[:, 0] <= 0.01 * max(n_tr[0], 1)) & (seen[:, 1] >= 3) & (n_tr[0] >= 5)).astype(float)
    # lines
    if lines:
        t0, t1 = min(x[0] for x in lines), max(x[0] for x in lines)
        lb, la = max(since - t0, 1.0), max(t1 - since, 1.0)
        cnt, tot = np.zeros((len(nodes), 2)), np.zeros((len(nodes), 2))
        for t, n, level, text, k in lines:
            if n in at:
                tot[at[n], t >= since] += k
                if reports_trouble(level, text):
                    cnt[at[n], t >= since] += k
        raw["trouble"] = np.clip(np.log((cnt[:, 1] / la + 0.02) / (cnt[:, 0] / lb + 0.02)), 0, 6)
        raw["trouble n"] = np.maximum(cnt[:, 1] / la - cnt[:, 0] / lb, 0)
        raw["silent"] = np.where(tot[:, 0] >= 5, np.clip(np.log((tot[:, 0] / lb + 1e-3) / (tot[:, 1] / la + 1e-3)), 0, 5), 0)
    lb, la = raw["load b"], raw["load a"]
    fell = np.where(lb > 0, np.clip(np.log((lb + 0.5) / (la + 0.5)), -3, 5), 0)
    has = np.array([n in has_load for n in nodes], bool)
    fell = np.where(has, fell, np.clip(rate, -3, 5))
    known = has | (seen[:, 0] >= 3)
    rest = fell - (np.median(fell[known]) if known.any() else 0)
    rest = np.where(known, np.clip(rest, -5, 5), 0)
    up = lambda k: np.minimum(np.log1p(np.maximum(raw[k], 0)), TOP)
    share = lambda v: v / v.max() if v.max() > 0 else v * 0
    hidden = ((seen.sum(1) == 0) & ~has & (raw["has delay"] == 0)).astype(float) * float(bool(spans) or has.any())
    busy = np.maximum(up("cpu+"), up("held+"))
    use = np.maximum.reduce([up("cpu+"), up("held+"), up("own+"), up("mem+")])
    leads = np.zeros(len(nodes))
    strong = {"d": np.maximum(up("wait+"), up("tail+")), "e": up("err+"), "m": raw["mem fell"] * 2, "f": np.maximum(rest, 0), "u": use, "o": up("own time"), "x": np.maximum(first, 0) * 5, "l": raw["trouble"]}
    for v in strong.values():
        if v.max() > 0.7:
            leads[v >= v.max() - 1e-9] += 1
    top = np.maximum.reduce(list(strong.values()))
    x = np.stack([up("wait+"), share(up("wait+")), up("tail+"), share(up("tail+")), share(raw["seconds"]), up("err+"), share(up("err+")), np.clip(raw["err more"] / (np.maximum(la, lb) + 1), 0, 1), up("cpu+"), share(up("cpu+")), up("cpu-"), np.clip(raw["mem fell"], 0, 4), share(raw["mem fell"]), up("mem+"),
                  np.clip(fell, 0, 5), rest, np.clip(-fell, 0, 3), up("held+"), up("again+"), up("own+"), share(up("own+")), up("own-"), np.clip(fail, 0, 1), share(np.maximum(fail, 0)), np.clip(first, 0, 1), up("own time"), share(raw["own seconds"]), less, nowhere, np.minimum(np.clip(raw["mem fell"], 0, 2), np.clip(np.maximum(rest, less), 0, 2)),
                  hidden, hidden * busy, raw["trouble"], share(raw["trouble n"]), raw["silent"], share(top), leads / 4, (seen.sum(1) > 0).astype(float), raw["has delay"], np.maximum(up("mem+"), up("mem-")), share(np.maximum(raw["mem+"], raw["mem-"])), np.clip(missing, 0, 1), share(missing), np.where((seen[:, 1] == 0) & (seen[:, 0] >= 5), 1.0, 0.0)], 1).astype(np.float32)
    case = np.array([strong["d"].max(), strong["e"].max(), max(strong["m"].max(), strong["f"].max()), use.max(), raw["trouble"].max(), max(fail.max(), 0) * 5, float(few_after < 5), log(len(nodes))], np.float32)
    assert x.shape[1] == len(NAMES) and len(case) == len(CASE)
    return np.nan_to_num(x), np.nan_to_num(case), asks


def table3(o) -> dict:
    nodes = sorted({c.rpartition("_")[0] for c in o.series} | {s.service for s in o.spans} | {x[1] for x in o.lines if x[1]})
    if len(nodes) < 2:
        return dict(nodes=nodes, y=np.zeros(0), healthy=not o.right)
    x, case, asks = few(o.times, o.series, o.since, o.spans, o.lines, nodes)
    at = {n: i for i, n in enumerate(nodes)}
    return dict(name=o.name, source=o.source, kind=o.kind, group=o.group, nodes=nodes, x=x, case=case, y=np.array([n in o.right for n in nodes]), healthy=not o.right, edges=np.array([(at[a], at[b]) for a, f in asks.items() for b in f if a in at and b in at], np.int32).reshape(-1, 2), system=o.note.get("system", ""))
