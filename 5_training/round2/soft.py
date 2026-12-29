"""What the readings, requests and log lines of each service show, in numbers that still mean something when little evidence is left.

signs.py asks for ten readings from before and three from after, five requests on either side, three lines of trouble. Below that it says nothing. Here every
difference is kept together with how much evidence stands behind it, so that a learned model can weigh a weak hint instead of losing it.
No name of a service, a system or a measure gets into the numbers; measures are only sorted into groups."""
from __future__ import annotations

from bisect import bisect_left
from collections import Counter, defaultdict
from math import log, log1p
from typing import Iterable

from .said import _called, reports_trouble, shape

GROUPS = (("held", ("throttl", "steal", "quota", "cfs")), ("again", ("restart", "oom", "killed", "not_ready", "not-ready", "evict")), ("error", ("error", "fail", "refused", "timeout", "5xx", "4xx")), ("wait", ("latency", "duration", "response", "-time", "wait", "delay", "lag", "seconds")), ("cpu", ("cpu",)), ("memory", ("mem", "heap", "rss")),
          ("load", ("workload", "load", "request", "throughput", "traffic", "rps", "qps")), ("own", ("disk", "socket", "net", "pool", "connection", "queue", "thread", "handle", "fd")))
PER_GROUP = ("ratio", "strength", "last")
READ = tuple(f"{g} {what}" for g, _ in GROUPS for what in PER_GROUP)
ASKED = ("work ratio", "work strength", "fails more", "fails strength", "fails first", "fails first, share", "whole ratio", "seen ratio", "tail ratio", "vanished", "reached before")
SAID = ("trouble now", "trouble before", "own trouble now", "named by others now", "named by others, share", "trouble rate up", "first in trouble", "lines ratio", "silent in log")
HAS = ("has readings", "readings before", "readings after", "has requests", "requests before", "requests after", "has lines", "missing now", "services")
SHAPE = ("askers", "asks", "end of the line", "first in line")
GONE = ("asked less by its askers", "asked less, strength", "its askers still come", "askers without it fail", "askers without it are slower", "came from nowhere", "comes with failures", "load against its askers", "load against the rest", "only its container is seen", "such services", "pace")
NAMES = READ + ASKED + SAID + HAS + SHAPE + GONE
CAP = log(50)
ERROR, WAIT, LOAD = (next(i for i, (g, _) in enumerate(GROUPS) if g == x) for x in ("error", "wait", "load"))


def group_of(measure: str) -> int | None:
    m = measure.lower()
    return next((i for i, (_, words) in enumerate(GROUPS) if any(w in m for w in words)), None)


def _clip(x: float, top: float = CAP) -> float:
    return max(-top, min(top, x))


def _mean(xs: list[float]) -> float:
    return sum(xs) / len(xs)


def _spread(xs: list[float]) -> float:
    m = _mean(xs)
    return (sum((x - m) ** 2 for x in xs) / len(xs)) ** 0.5


def _strength(before: list[float], after: list[float]) -> float:
    """How many standard errors apart, on a scale that grows slowly. With few values, or values that never vary, it stays careful."""
    b, a = _mean(before), _mean(after)
    floor = 0.05 * max(abs(a), abs(b)) + 1e-9
    se = ((max(_spread(before), floor) ** 2) / len(before) + (max(_spread(after), floor) ** 2) / len(after)) ** 0.5
    z = (a - b) / se
    return _clip(log1p(abs(z)) * (1 if z > 0 else -1), 6.0)


def _ratio(before: float, after: float, floor: float) -> float:
    return _clip(log((max(after, 0.0) + floor) / (max(before, 0.0) + floor)))


def _readings(times: list[float], series: dict[str, list], since: float) -> tuple[dict, dict]:
    cut, found, held = bisect_left(times, since), defaultdict(dict), defaultdict(lambda: [0, 0, 0, 0])
    for column, values in series.items():
        node, _, measure = column.rpartition("_")
        before, after = [v for v in values[:cut] if v is not None], [v for v in values[cut:] if v is not None]
        h = held[node]
        h[0], h[1], h[2], h[3] = max(h[0], len(before)), max(h[1], len(after)), cut, len(values) - cut
        g = group_of(measure)
        if g is None or not before or not after:
            continue
        b, a, tail = _mean(before), _mean(after), _mean(after[-max(len(after) // 3, 1):])
        floor = 0.02 * max(abs(b), abs(a), max(map(abs, before))) + 1e-9
        if GROUPS[g][0] == "error":
            floor = max(floor, 0.1 * max(1.0, max(map(abs, after))) if max(map(abs, after)) else 1.0)
        one = (_ratio(b, a, floor), _strength(before, after), _ratio(b, tail, floor))
        if g not in found[node] or abs(one[1]) > abs(found[node][g][1]):
            found[node][g] = one
    return found, held


def _requests(spans: list, since: float) -> tuple[dict, dict, dict]:
    """Per service: own work, failures, failures that begin there, and how often a request reaches it. Who asks whom comes along."""
    traces = defaultdict(list)
    for s in spans:
        traces[s.trace].append(s)
    n, stats, asks = [0, 0], defaultdict(lambda: ([], [], [0, 0], [0, 0], [0, 0], [0, 0], ([], []))), defaultdict(Counter)
    for found in traces.values():
        found.sort(key=lambda s: (s.start, -s.seconds))
        late = found[0].start >= since
        n[late] += 1
        at = {s.id: s for s in found if s.id}
        inner, fails_below, reached = defaultdict(float), set(), set()
        for i, s in enumerate(found):
            up = at.get(s.parent) if s.parent else None
            if up is None and not s.parent:
                up = next((o for o in reversed(found[:i]) if o.start <= s.start + 0.003 and o.end + 0.003 >= s.end and o.service != s.service), None)
            while up is not None and up.service == s.service and up.parent:
                up = at.get(up.parent)
            if up is not None and up is not s and up.service != s.service:
                inner[id(up)] += min(s.seconds, up.seconds)
                asks[up.service][s.service] += 1
                if s.failed:
                    fails_below.add(id(up))
        for s in found:
            st = stats[s.service]
            st[late].append(max(s.seconds - inner[id(s)], 0.0))
            st[6][late].append(s.seconds)
            st[2][late] += 1
            st[3][late] += s.failed
            st[4][late] += s.failed and id(s) not in fails_below
            reached.add(s.service)
        for r in reached:
            stats[r][5][late] += 1
    return stats, asks, dict(before=n[0], after=n[1])


def _gone(spans: list, since: float, asks: dict, readings: dict, held: dict, stats: dict, nodes: list[str]) -> dict[str, list[float]]:
    """Is a service still reached by those that ask it? Its askers are held against their own past: where they come as often as before and no longer get
    through to it, it has gone quiet, and nothing it writes itself would say so. A service that was hardly asked before and is now asked where others fail is a bystander."""
    traces: dict[str, list] = defaultdict(list)
    for s in spans:
        traces[s.trace].append(s)
    askers = defaultdict(set)
    for a, found in asks.items():
        for b in found:
            askers[b].add(a)
    n, times = [0, 0], ([], [])
    with_asker, reached, lacks_failed, lacks, took_with, took_without = (defaultdict(lambda: [0, 0]) for _ in range(6))
    seen, failing = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for found in traces.values():
        opened = min(s.start for s in found)
        late = opened >= since
        n[late] += 1
        times[late].append(opened)
        here, bad, longest = {s.service for s in found}, {s.service for s in found if s.failed}, defaultdict(float)
        for s in found:
            longest[s.service] = max(longest[s.service], s.seconds)
        for x in here:
            seen[x][late] += 1
            failing[x][late] += bool(bad - {x})
        for b, who in askers.items():
            near = who & here
            if not near:
                continue
            with_asker[b][late] += 1
            wait = max(longest[a] for a in near)
            if b in here:
                reached[b][late] += 1
                if not late:
                    took_with[b][0] += wait
            elif late:
                lacks[b][1] += 1
                lacks_failed[b][1] += bool(bad & near)
                took_without[b][1] += wait
    load = {x: r[LOAD][0] for x, r in readings.items() if LOAD in r}
    middle = sorted(load.values())[len(load) // 2] if load else 0.0
    unseen = {x for x, h in held.items() if h[0] + h[1] and x not in stats and not {LOAD, ERROR, WAIT} & set(readings.get(x, ()))}
    others = bool(stats) or bool(load)
    lasts = [max(times[k]) - min(times[k]) for k in (0, 1) if len(times[k]) > 2]
    pace = _clip(log((n[1] + 1) / max(lasts[1], 1e-9)) - log((n[0] + 1) / max(lasts[0], 1e-9)), 3.0) if len(lasts) == 2 and min(lasts) > 0 else 0.0
    out = {}
    for x in nodes:
        (vb, va), (cb, ca) = with_asker[x], reached[x]
        usual = cb / vb if vb else 0.0
        should = usual * va
        row = [_clip(log((ca + 0.5) / (va + 1)) - log((cb + 0.5) / (vb + 1)), 5.0) if va and vb else 0.0,
               _clip(log1p(abs(should - ca) / (should + 1) ** 0.5) * (1 if ca > should else -1), 5.0) if va and vb else 0.0,
               _clip(log((va + 0.5) / (n[1] + 1)) - log((vb + 0.5) / (n[0] + 1)), 4.0) if n[0] and n[1] and (va or vb) else 0.0,
               usual * lacks_failed[x][1] / (lacks[x][1] + 1),
               usual * _ratio(took_with[x][0] / cb, took_without[x][1] / lacks[x][1], 0.002) if cb and lacks[x][1] else 0.0,
               float(seen[x][0] <= 0.01 * n[0] and seen[x][1] >= 3 and n[0] >= 5), failing[x][1] / (seen[x][1] + 1)]
        near = [load[a] for a in askers.get(x, ()) if a in load]
        row += [load[x] - max(near) if x in load and near else 0.0, load[x] - middle if x in load else 0.0, float(x in unseen and others), log1p(len(unseen)) if others else 0.0, pace]
        out[x] = row
    return out


def _lines(lines: Iterable[tuple], since: float, names: list[str]) -> dict:
    lines = list(lines)
    called = _called(names)
    out = {n: dict(all=[0, 0], bad=[0, 0], own=0, first=float("inf"), named=0, by=set()) for n in names}
    seen, texts, first, last = {}, {}, float("inf"), float("-inf")
    for at, node, level, text, times in lines:
        first, last = min(first, at), max(last, at)
        if node not in out:
            continue
        key = (node, level, shape(text))
        if key not in seen:
            seen[key], texts[key] = [0, 0, float("inf")], text[:400]
        seen[key][at >= since] += times
        if at >= since:
            seen[key][2] = min(seen[key][2], at)
    for key, (before, after, when) in seen.items():
        node, level, _ = key
        o = out[node]
        o["all"][0] += before
        o["all"][1] += after
        if not reports_trouble(level, texts[key]):
            continue
        o["bad"][0] += before
        o["bad"][1] += after
        if after:
            o["first"] = min(o["first"], when)
            others = [n for n, pattern in called.items() if n != node and pattern.search(texts[key])]
            if not others:
                o["own"] += after
            for n in others:
                out[n]["named"] += after / len(others)
                out[n]["by"].add(node)
    span = (max(since - first, 1e-9), max(last - since, 1e-9)) if first < since <= last else (1.0, 1.0)
    return dict(nodes=out, spans=span, some=bool(lines))


def soft(times: list[float], series: dict[str, list], since: float, spans: list, lines: list, nodes: list[str]) -> tuple[dict[str, list[float]], dict[str, list[str]]]:
    """One row per service, in the order of NAMES, and whom each service asks."""
    readings, held = _readings(times, series, since)
    stats, asks, n = _requests(spans, since)
    heard = _lines(lines, since, sorted(set(nodes) | {s.service for s in spans} | {x[1] for x in lines if x[1]}))
    told, (long_before, long_after) = heard["nodes"], heard["spans"]
    gone = _gone(spans, since, asks, readings, held, stats, nodes)
    begins = sum(st[4][1] for st in stats.values())
    named = sum(o["named"] for o in told.values())
    start = min((o["first"] for o in told.values()), default=float("inf"))
    asked_by, rows = Counter(), {}
    for a, found in asks.items():
        asked_by.update(found.keys())
    for node in nodes:
        row = []
        for g in range(len(GROUPS)):
            row += readings.get(node, {}).get(g, (0.0, 0.0, 0.0))
        st = stats.get(node)
        if st:
            own_b, own_a, count, fail, first, reach, whole = st
            both = bool(own_b and own_a)
            rate = lambda k: (fail[k] + 0.5) / (count[k] + 1.0)
            row += [_ratio(_mean(own_b), _mean(own_a), 0.002) if both else 0.0, _strength(own_b, own_a) if both else 0.0,
                    (rate(1) - rate(0)) if count[1] else 0.0, _clip(log1p(fail[1]) - log1p(fail[0] * max(n["after"], 1) / max(n["before"], 1)), 6.0), log1p(first[1]), first[1] / begins if begins else 0.0,
                    _ratio(_mean(whole[0]), _mean(whole[1]), 0.002) if both else 0.0,
                    _clip(log((reach[1] + 0.5) / (n["after"] + 1)) - log((reach[0] + 0.5) / (n["before"] + 1)), 4.0) if n["before"] and n["after"] else 0.0,
                    _ratio(sorted(own_b)[int(len(own_b) * 0.9)], sorted(own_a)[int(len(own_a) * 0.9)], 0.002) if both else 0.0,
                    float(count[0] >= 3 and not count[1] and n["after"] >= 3), reach[0] / max(n["before"], 1)]
        else:
            row += [0.0] * len(ASKED)
        o = told.get(node)
        if o and heard["some"]:
            up = log((o["bad"][1] / long_after + 0.02) / (o["bad"][0] / long_before + 0.02))
            row += [log1p(o["bad"][1]), log1p(o["bad"][0]), log1p(o["own"]), log1p(o["named"]), o["named"] / named if named else 0.0, _clip(up), float(o["first"] == start < float("inf")),
                    _clip(log((o["all"][1] / long_after + 0.1) / (o["all"][0] / long_before + 0.1))), float(o["all"][0] >= 3 and not o["all"][1])]
        else:
            row += [0.0] * len(SAID)
        h = held.get(node, (0, 0, 0, 0))
        row += [float(h[0] + h[1] > 0), log1p(h[0]), log1p(h[1]), float(st is not None), log1p(st[2][0]) if st else 0.0, log1p(st[2][1]) if st else 0.0, float(bool(o) and sum(o["all"]) > 0),
                1 - h[1] / h[3] if h[3] and h[0] else 0.0, log(max(len(nodes), 1))]
        row += [log1p(asked_by[node]), log1p(len(asks.get(node, ()))), float(st is not None and not asks.get(node)), float(st is not None and not asked_by[node]), *gone[node]]
        rows[node] = row
    return rows, {a: [b for b in found if b in rows] for a, found in asks.items() if a in rows}
