"""The way of single requests through the services: where time is lost, where failures begin, and who is no longer reached.

The askers of a service are held against each other. Where one no longer reaches it, or is refused, while others still are served, the fault lies with
that one: a wrong address, a wait cut too short, a wrong key. Where nobody is served, it lies with the service. With one asker only, both stay open, and what
counts is whether the service that is no longer asked is still alive.

A span is one service's part in one request. Where spans carry no parent, the parent is the span that was open when this one began, and of
several the one whose service is known to call it. Time belongs to a service from its beginning until it asks the next one; what passes after
an answer, before the asker goes on, belongs to the one that answered: that is where late and lost answers show."""
from __future__ import annotations

import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from math import isfinite, log
from typing import Iterable

FILE = "traces.jsonl"
ENOUGH = 5  # requests before and after, or there is nothing to compare
SLACK = 0.003  # seconds by which clocks and roundings may disagree
USUAL = 0.9  # of a service's calls: whom it reaches this often is expected
GRPC_REFUSED, HTTP_REFUSED = (7, 16), (401, 403)
TOO_MANY = (8, 429)
MORE_CALLS, BEYOND_CHANCE = log(1.4), 4.0  # a request asks this much more than before, and by this many standard errors
STALL = 3.0  # times the longest own work ever seen before


@dataclass(slots=True)
class Span:
    trace: str
    service: str
    start: float
    seconds: float
    status: int = 0
    id: str = ""
    parent: str = ""

    @property
    def end(self) -> float:
        return self.start + self.seconds

    @property
    def failed(self) -> bool:
        return 0 < self.status < 100 or self.status >= 400

    @property
    def refused(self) -> bool:
        return self.status in GRPC_REFUSED + HTTP_REFUSED


@dataclass(frozen=True)
class Path:
    """One service, as shares of what all services show together."""

    gained: float = 0.0  # of the time lost, on its own work
    late: float = 0.0  # of the time lost, after its answers
    begins: float = 0.0  # of the failures, those that begin here
    missing: float = 0.0  # of the failures, those that begin where it should have been reached, unless others reach it
    refused: float = 0.0  # of the failures, those where it asked and was refused, unless others are refused as well
    shut: float = 0.0  # of the failures, those where it is reached by none of its several askers
    cut: float = 0.0  # of the failures, those where it alone does not reach a service that others reach
    denied: float = 0.0  # of the failures, those where it alone is refused by a service that serves others
    closed: float = 0.0  # of the failures, those where it refuses all of its several askers
    in_vain: tuple[tuple[str, float], ...] = ()  # whom it alone usually asks and no longer reaches, each with the share of the failures
    slower: bool = False  # its own work takes clearly longer than usual
    repeats: float = 0.0  # how many times more often than usual it asks one service in one request, in logarithms, where it is at least three times
    spoiled: float = 0.0  # of the failures, those that begin at an asker just after this one answered, where its answers became far quicker than usual
    asks: float = 0.0  # how many more calls one of its requests makes than before, in logarithms; a second try after a failure is no more asking
    stalls: float = 0.0  # of the time lost in requests that stand still far longer than any did before, the part that is lost in its own work
    spoils: float = 0.0  # of the failures, those that begin at one of several askers just after this one answered
    after: tuple[tuple[str, str, float], ...] = ()  # the askers whose failures begin just after this one answered: asker, whom it did not get to ask any more, share of the failures
    whom: tuple[str, ...] = ()  # the services it asks


def span(record: dict) -> Span | None:
    """Fields: trace, service, start (ISO text or seconds), seconds, status (HTTP or gRPC number), and id and parent where they are known."""
    try:
        start = moment(str(record["start"]))
        seconds, status = float(record["seconds"]), int(record.get("status") or 0)
        whole = isfinite(start) and isfinite(seconds) and seconds >= 0 and record["trace"] and record["service"]
        return Span(str(record["trace"]), str(record["service"]), start, seconds, status, str(record.get("id") or ""), str(record.get("parent") or "")) if whole else None
    except (KeyError, TypeError, ValueError, OverflowError):
        return None


def moment(text: str) -> float:
    try:
        return float(text)
    except ValueError:
        at = datetime.fromisoformat(text)
        return (at if at.tzinfo else at.replace(tzinfo=timezone.utc)).timestamp()


def _nested(spans: list[Span], calls: Counter) -> dict[int, list[Span]]:
    """The spans each span called, by position in the order of their beginning."""
    children: dict[int, list[Span]] = defaultdict(list)
    if any(s.parent for s in spans):
        at = {s.id: i for i, s in enumerate(spans)}
        for s in spans:
            if (i := at.get(s.parent)) is not None:
                children[i].append(s)
        return children
    for j, s in enumerate(spans):
        inside = [i for i in range(j) if spans[i].start <= s.start + SLACK and spans[i].end >= s.start - SLACK]
        around = [i for i in inside if spans[i].end + SLACK >= s.end]
        known = [i for i in inside if calls[spans[i].service, s.service]]
        if choice := [i for i in known if i in around] or known or around:
            children[choice[-1]].append(s)
    return children


def _calls(spans: list[Span], i: int, children: dict[int, list[Span]], at: dict[int, int]) -> list[Span]:
    """Whom a span asked, in order. A service's spans within its own span are part of it."""
    found = []
    for c in children.get(i, []):
        found += _calls(spans, at[id(c)], children, at) if c.service == spans[i].service else [c]
    return sorted(found, key=lambda c: c.start)


def _walk(traces: list[list[Span]], calls: Counter) -> list[tuple[Span, list[Span]]]:
    found = []
    for spans in traces:
        children, at = _nested(spans, calls), {id(s): i for i, s in enumerate(spans)}
        inner = {id(c) for i, its in children.items() for c in its if c.service == spans[i].service}
        found += [(s, _calls(spans, i, children, at)) for i, s in enumerate(spans) if id(s) not in inner]
    return found


def _times(walked: list[tuple[Span, list[Span]]]) -> tuple[dict[str, list[float]], dict[tuple[str, str], list[float]]]:
    """Seconds of own work per span, and seconds between an answer and the asker's next step."""
    own, late = defaultdict(list), defaultdict(list)
    for s, asked in walked:
        own[s.service].append(max(asked[0].start - s.start, 0.0) if asked else s.seconds)
        reached = s.start
        for c, then in zip(asked, [*(c.start for c in asked[1:]), s.end]):
            reached = max(reached, c.end)
            late[s.service, c.service].append(max(then - reached, 0.0))
    return own, late


def _more(before: list[float], after: list[float]) -> float:
    """By how many seconds the typical and the slow ones take longer, where they clearly do."""
    if len(before) < ENOUGH or len(after) < ENOUGH:
        return 0.0
    usual = statistics.quantiles(before, n=4, method="inclusive")
    now = statistics.quantiles(after, n=4, method="inclusive")
    return max(statistics.fmean(after) - statistics.fmean(before), 0.0) if now[2] > max(usual[2] * 4 / 3, usual[2] + SLACK) else 0.0


def _asks_more(before: list[tuple[Span, list[Span]]], after: list[tuple[Span, list[Span]]]) -> dict[str, float]:
    """Services whose requests ask others clearly more often than before."""
    count: list[dict[str, list[int]]] = [defaultdict(list), defaultdict(list)]
    for found, walked in zip(count, (before, after)):
        for s, asked in walked:
            again = sum(a.failed and a.service == b.service for a, b in zip(asked, asked[1:]))
            found[s.service].append(len(asked) - again)
    more = {}
    for n, now in count[1].items():
        usual = count[0].get(n, [])
        if min(len(usual), len(now)) < ENOUGH or not any(usual):
            continue
        rise = statistics.fmean(now) - statistics.fmean(usual)
        error = (statistics.pvariance(usual) / len(usual) + statistics.pvariance(now) / len(now)) ** 0.5
        ratio = log(max(statistics.fmean(now), 1e-9) / statistics.fmean(usual))
        if ratio >= MORE_CALLS and rise > BEYOND_CHANCE * error:
            more[n] = ratio
    return more


def _stalled(own: dict[str, list[float]], after: list[tuple[Span, list[Span]]], expected: dict[str, list[tuple[float, str]]]) -> dict[str, float]:
    """Seconds lost in requests that stood still at a service far longer than any did before. One that never reached somebody it usually asks may have waited
    for that one. A fault lasts and a hiccup passes, so it has to happen in the first half of the time since and in the second."""
    most, middle = {n: max(found) for n, found in own.items() if len(found) >= ENOUGH}, (min(s.start for s, _ in after) + max(s.start for s, _ in after)) / 2
    lost: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for s, asked in after:
        if s.service not in most or not {n for _, n in expected[s.service]} <= {c.service for c in asked}:
            continue
        stood = max(asked[0].start - s.start, 0.0) if asked else s.seconds
        if stood > STALL * most[s.service] + SLACK:
            lost[s.service][s.start >= middle] += stood - most[s.service]
    return {n: sum(halves) for n, halves in lost.items() if min(halves) > 0}


def follow(spans: Iterable[Span], since: float) -> dict[str, Path]:
    traces: dict[str, list[Span]] = defaultdict(list)
    for s in spans:
        traces[s.trace].append(s)
    ordered = [sorted(found, key=lambda s: (s.start, -s.seconds)) for found in traces.values()]
    earlier, later = [t for t in ordered if t[0].start < since], [t for t in ordered if t[0].start >= since]
    if len(earlier) < ENOUGH or len(later) < ENOUGH:
        return {}
    calls: Counter = Counter((s.service, c.service) for s, asked in _walk(earlier, Counter()) for c in asked)
    calls = Counter({pair: n for pair, n in calls.items() if n >= ENOUGH})
    before, after = _walk(earlier, calls), _walk(later, calls)
    (own, late), (own_now, late_now) = _times(before), _times(after)
    gained = {n: _more(own[n], own_now[n]) * len(own_now[n]) for n in own_now if n in own}
    lost: dict[str, float] = defaultdict(float)
    for (asker, asked), found in late_now.items():
        lost[asked] += _more(late.get((asker, asked), []), found) * len(found)
    spans_of, usual, place = Counter(s.service for s, _ in before), Counter(), defaultdict(list)
    for s, asked in before:
        usual.update((s.service, n) for n in {c.service for c in asked})
        for i, c in enumerate(asked):
            place[s.service, c.service].append(i)
    expected, reached_now = defaultdict(list), {(s.service, c.service) for s, asked in after for c in asked}
    for (asker, asked), n in usual.items():
        if n >= USUAL * spans_of[asker] or (n >= ENOUGH and (asker, asked) not in reached_now):
            expected[asker].append((statistics.fmean(place[asker, asked]), asked))
    begins, missed, turned_away, served = Counter(), Counter(), Counter(), Counter()
    askers = {id(c): s.service for s, asked in after for c in asked}
    served.update((s.service, c.service) for s, asked in after for c in asked if not c.refused)
    for s, asked in after:
        if not s.failed or any(c.failed for c in asked):
            continue
        reached = {c.service for c in asked}
        decided = s.refused or s.status in TOO_MANY  # it turned the request away itself, before it would have asked anybody
        if not decided and (gone := next((n for _, n in sorted(expected[s.service]) if n not in reached), None)):
            missed[s.service, gone] += 1
            continue
        begins[s.service] += 1
        if s.refused and id(s) in askers:
            turned_away[askers[id(s)], s.service] += 1
    spoiled = Counter()
    quick = {n for n in own_now if len(own.get(n, [])) >= ENOUGH and len(own_now[n]) >= ENOUGH and statistics.median(own_now[n]) <= statistics.median(own[n]) / 2}
    for s, asked in after:
        if s.failed and asked and not any(c.failed for c in asked) and asked[-1].service in quick and not (s.refused or s.status in TOO_MANY):
            spoiled[asked[-1].service] += 1
    after_answer: dict[str, Counter] = defaultdict(Counter)
    for s, asked in after:
        if s.failed and asked and not any(c.failed for c in asked) and not (s.refused or s.status in TOO_MANY):
            gone = next((n for _, n in sorted(expected[s.service]) if n not in {c.service for c in asked}), "")
            after_answer[asked[-1].service][s.service, gone] += 1
    spoils = {n: sum(found.values()) for n, found in after_answer.items() if len({asker for asker, _ in found}) > 1}
    asks, stalled = _asks_more(before, after), _stalled(own, after, expected)
    repeats = {}
    usual_per_request = _per_request(before)
    for asker, now in _per_request(after).items():
        usual_counts = usual_per_request.get(asker, {})
        rise = max((log(n / usual_counts[c]) for c, n in now.items() if usual_counts.get(c)), default=0.0)
        if rise >= log(3) and spans_of[asker] >= ENOUGH:
            repeats[asker] = rise
    bad = missed + turned_away
    missing, shut, cut, refused, closed, denied = (Counter() for _ in range(6))
    in_vain: dict[str, dict[str, int]] = defaultdict(dict)
    for (asker, asked), n in missed.items():
        verdict = _others(asker, asked, served, bad)
        cut[asker] += n * (verdict == "served")
        shut[asked] += n * (verdict == "failing")
        missing[asked] += n * (verdict != "served")
        if verdict == "nobody":
            in_vain[asker][asked] = n
    for (asker, asked), n in turned_away.items():
        verdict = _others(asker, asked, served, bad)
        denied[asker] += n * (verdict == "served")
        closed[asked] += n * (verdict == "failing")
        refused[asker] += n * (verdict != "failing")
    time, failures = sum(gained.values()) + sum(lost.values()), sum(begins.values()) + sum(missed.values())
    usual_time = statistics.fmean(max(s.end for s in t) - t[0].start for t in earlier) * len(later)
    time, standing = max(time, usual_time / 3), max(sum(stalled.values()), usual_time / 3)
    of = lambda amount, whole: amount / whole if whole else 0.0
    failures = failures if failures >= ENOUGH else 0
    names = {s.service for t in ordered for s in t}
    return {n: Path(of(gained.get(n, 0.0), time), of(lost.get(n, 0.0), time), of(begins[n], failures), of(missing[n], failures), of(refused[n], failures),
                    of(shut[n], failures), of(cut[n], failures), of(denied[n], failures), of(closed[n], failures),
                    tuple((other, of(count, failures)) for other, count in in_vain[n].items()), gained.get(n, 0.0) > 0, repeats.get(n, 0.0), of(spoiled[n], failures),
                    asks.get(n, 0.0), of(stalled.get(n, 0.0), standing), of(spoils.get(n, 0), failures),
                    tuple((asker, gone, of(count, failures)) for (asker, gone), count in after_answer[n].items()), tuple(sorted(b for a, b in calls if a == n))) for n in names}


def _per_request(walked: list[tuple[Span, list[Span]]]) -> dict[str, dict[str, float]]:
    """How often a service asks each other one in one of its requests, on average, counting only the requests in which it asks it."""
    count, requests = defaultdict(Counter), defaultdict(Counter)
    for s, asked in walked:
        found = Counter(c.service for c in asked)
        count[s.service].update(found)
        requests[s.service].update(found.keys())
    return {a: {c: n / requests[a][c] for c, n in found.items()} for a, found in count.items()}


def _others(asker: str, asked: str, served: Counter, bad: Counter) -> str:
    """How the other askers of the same service fare."""
    others = {a for a, b in (*served, *bad) if b == asked and a != asker}
    fine, hurt = sum(served[a, asked] for a in others), sum(bad[a, asked] for a in others)
    mine = bad[asker, asked] / (bad[asker, asked] + served[asker, asked])
    return "nobody" if fine + hurt < ENOUGH else "served" if hurt / (fine + hurt) <= mine / 3 else "failing"


def calls_between(spans: Iterable[Span]) -> list[tuple[str, str, int]]:
    """Who asks whom, read from the requests, with how many times: the services' dependency map. Where spans carry no parent, a call is inferred
    as in follow(): first from time alone, then again with the pairs seen often enough."""
    traces: dict[str, list[Span]] = defaultdict(list)
    for s in spans:
        traces[s.trace].append(s)
    ordered = [sorted(found, key=lambda s: (s.start, -s.seconds)) for found in traces.values()]
    first = Counter((s.service, c.service) for s, asked in _walk(ordered, Counter()) for c in asked)
    known = Counter({pair: n for pair, n in first.items() if n >= ENOUGH})
    found = Counter((s.service, c.service) for s, asked in _walk(ordered, known) for c in asked)
    return sorted(((a, b, n) for (a, b), n in found.items() if n >= ENOUGH and a != b), key=lambda x: (-x[2], x[0], x[1]))


ASKS_AGAIN = 0.15  # of a service's requests, now and as a rise on before: twice the largest rise of any healthy learning recording (0.07)


def asks_again(spans: Iterable[Span], since: float, before_at_most: float = 1.0) -> dict[str, float]:
    """The services that now, in clearly more of their requests than before, ask one callee again after it has already answered well
    (a retry follows a failure; asking again after a good answer is the service's own doing: a cache that emptied, a loop that asks twice).
    Each with the share of its requests in which it does so now. A service that did so before in more than `before_at_most` of its requests is left out:
    then it belongs to its work, and how often it comes about changes from hour to hour."""
    traces: dict[str, list[Span]] = defaultdict(list)
    for s in spans:
        traces[s.trace].append(s)
    ordered = [sorted(found, key=lambda s: (s.start, -s.seconds)) for found in traces.values()]
    earlier, later = [t for t in ordered if t[0].start < since], [t for t in ordered if t[0].start >= since]
    if len(earlier) < ENOUGH or len(later) < ENOUGH:
        return {}
    calls = Counter((s.service, c.service) for s, asked in _walk(earlier, Counter()) for c in asked)
    calls = Counter({pair: n for pair, n in calls.items() if n >= ENOUGH})

    def again(asked: list[Span]) -> bool:
        answered = set()
        for c in sorted(asked, key=lambda c: c.start):
            if c.service in answered:
                return True
            if not c.failed:
                answered.add(c.service)
        return False

    def share(walked) -> dict[str, tuple[int, int]]:
        found: dict[str, list[int]] = defaultdict(lambda: [0, 0])
        for s, asked in walked:
            found[s.service][0] += again(asked)
            found[s.service][1] += 1
        return found
    before, after = share(_walk(earlier, calls)), share(_walk(later, calls))
    out = {}
    for n, (k, m) in after.items():
        kb, mb = before.get(n, (0, 0))
        if m >= ENOUGH and mb >= ENOUGH and k / m >= ASKS_AGAIN and k / m - kb / mb >= ASKS_AGAIN and kb / mb <= before_at_most:
            out[n] = round(k / m, 2)
    return out


def tells(paths: dict[str, Path] | None) -> bool:
    """Is there anything in the requests that points somewhere?"""
    return any(max(p.gained, p.late, p.begins, p.missing, p.cut, p.stalls, p.spoils) >= 1 / 3 or p.asks for p in (paths or {}).values())
