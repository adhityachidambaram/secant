"""Prometheus series as the readings of a service. Series that differ only in a label say one thing together: requests by code or by path add up, and the
failed ones stand beside them. A counter only ever rises, so what is read is how fast. A histogram's sum and count give the mean time."""
from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Callable, Iterable
from statistics import median

Sample = tuple[float, str, float]  # (time, <service>_<measure>, value)
Raw = tuple[float, str, str, dict[str, str], float]  # (time, service, metric name, labels, value)

_CODES = ("code", "status", "status_code", "http_status", "http_status_code", "http_response_status_code", "response_code", "grpc_code", "grpc_status", "outcome", "result", "status_class")
_FAILED = re.compile(r"^(5\d\d|5xx|error|errors|failed|failure|fail|timeout|exception|server_error|unknown|deadline_?exceeded|internal|unavailable|data_?loss|resource_?exhausted|aborted)$", re.I)
_PARTS = re.compile(r"_(sum|count|bucket)$")


def readings(raw: Iterable[Raw], kinds: dict[str, str], measure: Callable[[str, dict[str, str]], str]) -> list[Sample]:
    """kinds: what the # TYPE lines call each metric."""
    raw = list(raw)
    names = {name for _, _, name, _, _ in raw}
    timed = {base for n in names if (base := _PARTS.sub("", n)) != n and (kinds.get(base) in ("histogram", "summary") or {f"{base}_sum", f"{base}_count"} <= names)}
    groups: dict[tuple[str, str, str], dict[tuple, dict[float, float]]] = defaultdict(lambda: defaultdict(dict))
    for at, node, name, labels, value in raw:
        if name.endswith("_bucket") and _PARTS.sub("", name) in timed:  # the shares of a histogram: its sum and count say what is needed
            continue
        groups[node, name, labels.get("quantile", "")][tuple(sorted(labels.items()))][at] = value
    out: list[Sample] = []
    done: dict[tuple[str, str], dict[float, float]] = {}
    for (node, name, quantile), series in groups.items():
        base = _PARTS.sub("", name)
        counts = kinds.get(name) == "counter" or name.endswith("_total") or base in timed and name != base
        series, adds_up = _on_one_clock(series), counts
        began = min(at for values in series.values() for at in values)
        if counts := counts and any(len(values) > 1 for values in series.values()) and not _goes_up_and_down(series.values()):
            series = {labels: _pace(values, began) for labels, values in series.items()}
        if base in timed and name != base:
            done[node, name] = _together(series.values(), sum)
            continue
        said = measure(name, dict(quantile=quantile) if quantile else {})
        column = f"{node}_{said}"
        whole = _together(series.values(), sum if adds_up or _coded(series) else max)
        out += [(at, column, v) for at, v in whole.items()]
        if _coded(series):
            failed = _together((values for labels, values in series.items() if any(k in _CODES and _FAILED.match(v) for k, v in labels)), sum)
            out += [(at, f"{node}_{_about(said, 'errors')}", failed.get(at, 0.0)) for at in whole]
    for node, base in {(node, _PARTS.sub("", name)) for node, name in done}:
        total, count = done.get((node, f"{base}_sum"), {}), done.get((node, f"{base}_count"), {})
        said = measure(base, {})
        mean = f"{node}_{_about(said, 'latency')}" if re.search(r"(seconds|_ms|duration|latency|time)$", base) else f"{node}_{said}"
        out += [(at, mean, total[at] / count[at]) for at in total if count.get(at)]
        out += [(at, f"{node}_{_about(said, 'requests')}", v) for at, v in count.items()]
        if not count:
            out += [(at, f"{node}_{said}", v) for at, v in total.items()]
    return sorted(out, key=lambda s: s[0])


def _about(said: str, what: str) -> str:
    """http-requests about errors is http-errors: one name for one thing, so that errors are never read as load."""
    words = [w for w in re.sub(r"requests?", "", said).split("-") if w and w != what]
    return "-".join([*words, what])


def _coded(series: dict[tuple, dict[float, float]]) -> bool:
    """Told apart by how the requests ended. One code for all of them says nothing."""
    return len({v for labels in series for k, v in labels if k in _CODES}) > 1


def _on_one_clock(series: dict[tuple, dict[float, float]]) -> dict[tuple, dict[float, float]]:
    """Targets are read a few seconds apart. Series of one service that never share a moment are put on the clock of their usual step."""
    if len(series) < 2 or len({frozenset(values) for values in series.values()}) == 1 or set.intersection(*(set(v) for v in series.values())):
        return series
    steps = [b - a for values in series.values() for a, b in zip(sorted(values), sorted(values)[1:])]
    if not steps or not (step := median(steps)):
        return series
    return {labels: {(at // step) * step: v for at, v in sorted(values.items())} for labels, values in series.items()}


def _goes_up_and_down(series: Iterable[dict[float, float]]) -> bool:
    """Called a counter and used as a level: it falls time and again. A counter falls only when its service starts anew."""
    steps = [(values[a], values[b]) for values in series for a, b in zip(sorted(values), sorted(values)[1:])]
    falls = sum(b < a for a, b in steps)
    return falls > 2 and falls > 0.1 * len(steps)


def _pace(values: dict[float, float], began: float) -> dict[float, float]:
    """How much a counter rose a second. One that starts again at nothing has risen by what it shows; one that first shows up later rose from nothing."""
    times = sorted(values)
    steps = [b - a for a, b in zip(times, times[1:])]
    out = {b: (values[b] - values[a] if values[b] >= values[a] else values[b]) / (b - a) for a, b in zip(times, times[1:])}
    if times[0] > began and steps:
        out[times[0]] = values[times[0]] / median(steps)
    return out


def _together(series: Iterable[dict[float, float]], how: Callable) -> dict[float, float]:
    at: dict[float, list[float]] = defaultdict(list)
    for values in series:
        for t, v in values.items():
            at[t].append(v)
    return {t: how(v) for t, v in sorted(at.items())}
