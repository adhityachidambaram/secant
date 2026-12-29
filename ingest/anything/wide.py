"""Recognise time-indexed service telemetry without treating business tables as metrics."""
from datetime import datetime, timezone
from math import isfinite
import re

from .times import moment

_CLOCK = re.compile(r"(?:time|timestamp|ts|epoch|datetime|at)(?:_utc)?$", re.I)
_METRIC = re.compile(r"(.+?)_(errors?|failures?|latency|cpu|memory|requests?|lag|disk|connections?|pool|queue|dropped|timeouts?|cache_miss|throughput)(?:_.*)?$", re.I)


def samples(rows: list[dict]) -> list[tuple[float, str, float]]:
    if len(rows) < 2 or None in rows[0]:
        return []
    clocks = [k for k in rows[0] if _CLOCK.fullmatch(k.strip())]
    if len(clocks) != 1:
        return []
    clock = clocks[0]
    columns = {}
    for key in rows[0]:
        if key == clock:
            continue
        match = _METRIC.fullmatch(re.sub(r"[. -]+", "_", key.strip()))
        if not match:
            if re.fullmatch(r"[a-zA-Z][\w.-]*_(multiplier|threshold|limit|ratio|rate)", key):
                columns[key] = key
                continue
            return []
        service, metric = match.groups()
        columns[key] = service + "_" + metric.lower().replace("_", "")
    if not columns or len(set(columns.values())) != len(columns):
        return []
    output = []
    for row in rows:
        at = moment(row.get(clock))
        if not at or None in row:
            return []
        stamp = datetime.fromisoformat(at).replace(tzinfo=timezone.utc).timestamp()
        for key, label in columns.items():
            if row.get(key) in ("", None):
                continue
            try:
                value = float(row[key])
            except ValueError:
                return []
            if not isfinite(value):
                return []
            output.append((stamp, label, value))
    return output
