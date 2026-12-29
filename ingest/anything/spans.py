"""Requests and readings in the formats that tracing and monitoring tools export: OpenTelemetry (OTLP JSON), Jaeger, Zipkin, and Prometheus.

Each is recognised by its content, never by its file name. Requests become Secant's spans (trace, service, start, seconds, status, id, parent),
which secant_court/paths.py follows; readings become rows of telemetry.csv (time, <service>_<measure>). Only names, times, numbers and status
codes are kept: span names, attributes, events and label values other than the service's name are never read, so no text of a request reaches the engine."""
from __future__ import annotations

import math
from decimal import Decimal
import re
from collections import Counter, defaultdict
from typing import Any, Iterable

from .series import readings
from .times import moment

# OTLP status codes: 0 unset, 1 ok, 2 error. Secant's spans carry an HTTP-like number; an error without a known number is 500.
_OTLP_ERROR = 2
_SERVICE_KEYS = ("service.name", "service", "service_name", "serviceName", "job", "container", "container_name", "pod", "app", "application", "instance")
_STATUS_KEYS = ("http.status_code", "http.response.status_code", "rpc.grpc.status_code", "status_code", "status")


def _seconds(value: Any, unit: float) -> float | None:
    """A count of units since 1970 as seconds. Whole numbers are divided exactly: nanoseconds since 1970 have more digits than a float holds."""
    if isinstance(value, int) or (isinstance(value, str) and value.strip().lstrip("-").isdigit()):
        return float(Decimal(int(value)) / Decimal(int(unit)))  # rounded once, to the nearest float
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number / unit if math.isfinite(number) else None


# auditor A7: how a request ended, in words. gRPC counts 0 to 16; those that are the caller's own fault are no failure of the service.
_GRPC = ("OK", "CANCELLED", "UNKNOWN", "INVALID_ARGUMENT", "DEADLINE_EXCEEDED", "NOT_FOUND", "ALREADY_EXISTS", "PERMISSION_DENIED", "RESOURCE_EXHAUSTED", "FAILED_PRECONDITION", "ABORTED",
         "OUT_OF_RANGE", "UNIMPLEMENTED", "INTERNAL", "UNAVAILABLE", "DATA_LOSS", "UNAUTHENTICATED")
_WORDS = {"ERROR": 500, "ERR": 500, "FAILED": 500, "FAILURE": 500, "FAULT": 500, "STATUS_CODE_ERROR": 500, "TIMEOUT": 504, "TIMED_OUT": 504, "DEADLINE_EXCEEDED": 504, "UNAVAILABLE": 503,
          "UNKNOWN": 500, "INTERNAL": 500, "INTERNAL_ERROR": 500, "DATA_LOSS": 500, "RESOURCE_EXHAUSTED": 503, "ABORTED": 500, "UNIMPLEMENTED": 501}


def _status(tags: dict[str, Any], error: bool) -> int:
    """An HTTP-like number. A request that is marked as an error counts as one, also when its reply said 200."""
    said = 200
    for key in _STATUS_KEYS:
        if key in tags:
            try:
                said = int(float(tags[key]))
            except (TypeError, ValueError):
                word = str(tags[key]).strip().upper().replace(" ", "_").removeprefix("STATUSCODE.")
                if word not in _WORDS:
                    continue
                said = _WORDS[word]
            if "grpc" in key and 0 < said < len(_GRPC):
                said = _WORDS.get(_GRPC[said], 400)
            break
    return 500 if error and said < 400 else said


def _attrs(items: Any) -> dict[str, Any]:
    """OTLP keeps attributes as [{"key": k, "value": {"stringValue": v}}]."""
    out: dict[str, Any] = {}
    for a in items or []:
        if isinstance(a, dict) and "key" in a:
            v = a.get("value") or {}
            out[str(a["key"])] = next(iter(v.values()), None) if isinstance(v, dict) and v else v
    return out


def _otlp(value: dict) -> list[dict]:
    found = []
    for rs in value.get("resourceSpans") or value.get("resource_spans") or []:
        service = str(_attrs((rs.get("resource") or {}).get("attributes")).get("service.name") or "")
        for ss in rs.get("scopeSpans") or rs.get("scope_spans") or rs.get("instrumentationLibrarySpans") or []:
            for s in ss.get("spans") or []:
                begun, ended = s.get("startTimeUnixNano") or s.get("start_time_unix_nano"), s.get("endTimeUnixNano") or s.get("end_time_unix_nano")
                start, end = _seconds(begun, 1e9), _seconds(ended, 1e9)
                length = (float(Decimal(int(ended) - int(begun)) / Decimal(10**9)) if str(begun).isdigit() and str(ended).isdigit()  # from the exact numbers, not two large floats
                          else end - start if start is not None and end is not None else None)
                code = (s.get("status") or {}).get("code")
                error = code in (_OTLP_ERROR, "STATUS_CODE_ERROR", "ERROR")
                if service and start is not None and length is not None and s.get("traceId"):
                    found.append(dict(trace=str(s["traceId"]), service=service, start=start, seconds=max(length, 0.0), status=_status(_attrs(s.get("attributes")), error),
                                      id=str(s.get("spanId") or ""), parent=str(s.get("parentSpanId") or "")))
    return found


def _jaeger(value: dict) -> list[dict]:
    found = []
    for t in value.get("data") or []:
        if not isinstance(t, dict):
            continue
        processes = {k: str((p or {}).get("serviceName") or "") for k, p in (t.get("processes") or {}).items()}
        for s in t.get("spans") or []:
            tags = {str(x.get("key")): x.get("value") for x in s.get("tags") or [] if isinstance(x, dict)}
            parent = next((str(r.get("spanID")) for r in s.get("references") or [] if isinstance(r, dict) and r.get("refType") == "CHILD_OF"), "")
            service = processes.get(s.get("processID"), "") or str((s.get("process") or {}).get("serviceName") or "")
            start, seconds = _seconds(s.get("startTime"), 1e6), _seconds(s.get("duration"), 1e6)
            if service and start is not None and seconds is not None and s.get("traceID"):
                found.append(dict(trace=str(s["traceID"]), service=service, start=start, seconds=max(seconds, 0.0), status=_status(tags, tags.get("error") in (True, "true")),
                                  id=str(s.get("spanID") or ""), parent=parent))
    return found


def _zipkin(items: list) -> list[dict]:
    found = []
    for s in items:
        tags = s.get("tags") or {}
        service = str((s.get("localEndpoint") or {}).get("serviceName") or "")
        start, seconds = _seconds(s.get("timestamp"), 1e6), _seconds(s.get("duration", 0), 1e6)
        if service and start is not None and seconds is not None:
            found.append(dict(trace=str(s["traceId"]), service=service, start=start, seconds=max(seconds, 0.0), status=_status(tags, "error" in tags),
                              id=str(s.get("id") or ""), parent=str(s.get("parentId") or "")))
    return found


def _plain(items: list) -> list[dict]:
    """Span records already in a plain shape: a trace id, a service, a start and a duration or an end, under the usual spellings."""
    pick = lambda d, *keys: next((d[k] for k in keys if k in d and d[k] not in (None, "")), None)
    found = []
    for s in items:
        trace, service = pick(s, "trace", "trace_id", "traceId", "traceID"), pick(s, *_SERVICE_KEYS)
        begun = pick(s, "start", "start_time", "startTime", "timestamp", "begin")
        at = moment(begun) if not isinstance(begun, (int, float)) else None
        start = (float(begun) if isinstance(begun, (int, float)) and begun < 1e11 else _seconds(begun, 1e3 if begun < 1e14 else 1e6 if begun < 1e17 else 1e9)) if isinstance(begun, (int, float)) else (_iso_seconds(at) if at else None)
        seconds = _seconds(pick(s, "seconds", "duration_s"), 1) if pick(s, "seconds", "duration_s") is not None else _seconds(pick(s, "duration_ms", "elapsed_ms"), 1e3)
        if seconds is None and (ended := pick(s, "end", "end_time", "endTime")) is not None and start is not None:
            e = moment(ended)
            seconds = _iso_seconds(e) - start if e else None
        if trace and service and start is not None and seconds is not None:
            found.append(dict(trace=str(trace), service=str(service), start=start, seconds=max(seconds, 0.0), status=_status(s, bool(pick(s, "error"))),
                              id=str(pick(s, "id", "span_id", "spanId", "spanID") or ""), parent=str(pick(s, "parent", "parent_id", "parentSpanId", "parentId") or "")))
    return found


def _iso_seconds(text: str) -> float:
    from datetime import datetime, timezone
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc).timestamp()


def spans_in(value: Any) -> tuple[str, list[dict]] | None:
    """(format, spans) when a parsed JSON value holds requests, else None."""
    if isinstance(value, dict) and (value.get("resourceSpans") or value.get("resource_spans")):
        return "OpenTelemetry", _otlp(value)
    if isinstance(value, dict) and isinstance(value.get("data"), list) and any(isinstance(t, dict) and "spans" in t and "processes" in t for t in value["data"]):
        return "Jaeger", _jaeger(value)
    if isinstance(value, list) and value and all(isinstance(s, dict) for s in value):
        if all("traceId" in s and "id" in s and ("localEndpoint" in s or "timestamp" in s) for s in value):
            return "Zipkin", _zipkin(value)
        if all(any(k in s for k in ("trace", "trace_id", "traceId", "traceID")) and any(k in s for k in _SERVICE_KEYS) for s in value):
            found = _plain(value)
            return ("spans", found) if found else None
    if isinstance(value, list) and value and all(isinstance(x, dict) and (x.get("resourceSpans") or x.get("resource_spans")) for x in value):  # OTLP written one export per line
        return "OpenTelemetry", [s for x in value for s in _otlp(x)]
    return None


# Prometheus -------------------------------------------------------------------------------------------------------------------------------------
_SAMPLE = re.compile(r"^([A-Za-z_:][A-Za-z0-9_:]*)(\{(.*)\})?\s+([-+]?(?:\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+|NaN|[-+]?Inf))(?:\s+(-?\d+))?\s*$")
_TYPED = re.compile(r"^# TYPE (\S+) (\w+)")
_LABEL = re.compile(r'([A-Za-z_][A-Za-z0-9_]*)\s*=\s*"((?:[^"\\]|\\.)*)"')


def is_prometheus_text(text: str) -> bool:
    lines = [x for x in text.splitlines()[:200] if x.strip()]
    samples = [x for x in lines if not x.startswith("#")]
    return bool(samples) and (any(x.startswith(("# TYPE", "# HELP")) for x in lines) or sum(bool(_SAMPLE.match(x)) for x in samples) >= 0.9 * len(samples)) and sum(bool(_SAMPLE.match(x)) for x in samples) >= 0.8 * len(samples)


def _node(labels: dict[str, str]) -> str | None:
    return next((labels[k] for k in ("service", "service_name", "job", "container", "container_name", "pod", "app", "instance") if labels.get(k)), None)


def prometheus_text(text: str, scraped_at: float | None = None) -> list[tuple[float, str, float]]:
    """(time, column, value). A sample without its own timestamp belongs to the scrape time, when one is known."""
    out, kinds = [], {}
    for line in text.splitlines():
        m = _SAMPLE.match(line.strip())
        if not m:
            if said := _TYPED.match(line):
                kinds[said.group(1)] = said.group(2)
            continue
        name, labels, value, stamp = m.group(1), dict(_LABEL.findall(m.group(3) or "")), float(m.group(4)), m.group(5)
        at = int(stamp) / 1000 if stamp else scraped_at
        node = _node(labels)
        if at is not None and node and math.isfinite(value):
            out.append((at, node, name, labels, value))
    return readings(out, kinds, _measure)


def prometheus_json(value: Any) -> list[tuple[float, str, float]] | None:
    """The answer of the Prometheus HTTP API to a range or instant query."""
    if not (isinstance(value, dict) and isinstance(value.get("data"), dict) and value["data"].get("resultType") in ("matrix", "vector")):
        return None
    out = []
    for r in value["data"].get("result") or []:
        labels = {str(k): str(v) for k, v in (r.get("metric") or {}).items()}
        node, name = _node(labels), labels.get("__name__", "value")
        pairs = r.get("values") or ([r["value"]] if r.get("value") else [])
        for at, v in pairs:
            number = _seconds(v, 1)
            if node and number is not None:
                out.append((float(at), node, name, labels, number))
    return readings(out, {}, _measure)


def _measure(name: str, labels: dict[str, str]) -> str:
    """A metric name in words the engine knows: latency, error, cpu, mem, workload. The words of the name stay; quantiles are told apart."""
    base = re.sub(r"_(total|seconds|bytes|count|sum)$", "", name)
    if (q := labels.get("quantile")) is not None:
        base = f"{base}-{round(float(q) * 100)}"
    return re.sub(r"[^A-Za-z0-9-]+", "-", base).strip("-") or "value"


_POD = re.compile(r"^(.+?)-(?:[a-z0-9]{5,10}-)?[a-z0-9]{5,}$")


_K8S = "[bcdfghjklmnpqrstvwxz2456789]"  # the letters Kubernetes uses in the hash and suffix of a pod's name: no vowels, so words rarely fit
_K8S_POD = re.compile(rf"^(.+?)-{_K8S}{{6,10}}-{_K8S}{{5}}$")


def _generated(suffix: str) -> bool:
    """A suffix a machine gave: it holds a digit, or only the consonants Kubernetes draws from. A word such as "history" or "worker" is not one."""
    return any(ch.isdigit() for ch in suffix) or re.fullmatch(rf"{_K8S}+(-{_K8S}+)?", suffix) is not None


def pod_names(names: Iterable[str], services: set[str]) -> dict[str, str]:
    """Which names are pods of a service, and of which. A name is read as a pod when what is left after its suffix is a service the requests
    know, or when it has the exact shape Kubernetes gives a pod (checkout-7c9d8f6b5c-x2k9p) and a second pod of the same service is seen too."""
    names = set(names)
    shaped = {n: m.group(1) for n in names if (m := _K8S_POD.match(n))}
    copies = Counter(shaped.values())
    out: dict[str, str] = {}
    for n in names - services:
        m = _POD.match(n)
        if m and m.group(1) in services and _generated(n[len(m.group(1)) + 1:]):  # review F5: "order-history" is a service of its own, not a copy of "order"
            out[n] = m.group(1)
        elif n in shaped and (shaped[n] in services or copies[shaped[n]] >= 2):
            out[n] = shaped[n]
    return out


def as_services(samples: list[tuple[float, str, float]], services: set[str], pods: dict[str, str] | None = None) -> tuple[list[tuple[float, str, float]], dict[str, str]]:
    """Readings labelled with a pod or instance name (payments-7f9c6d-x2k4q) belong to the service (payments). Two pods of one service at one
    moment are averaged into one reading."""
    nodes = {c.rpartition("_")[0] for _, c, _ in samples}
    renamed = {n: s for n, s in (pods if pods is not None else pod_names(nodes, services)).items() if n in nodes}
    if not renamed:
        return samples, {}
    together: dict[tuple[float, str], list[float]] = defaultdict(list)
    for at, column, value in samples:
        node, _, measure = column.rpartition("_")
        together[(at, f"{renamed.get(node, node)}_{measure}")].append(value)
    return [(at, column, sum(v) / len(v)) for (at, column), v in together.items()], renamed


def readings_csv(samples: Iterable[tuple[float, str, float]], also: str = "") -> str:
    """Rows on one clock, one column per reading, joined with readings already written as telemetry.csv text. The engine compares each
    column with itself."""
    import csv
    import io
    from secant_court.paths import moment as seconds
    rows: dict[float, dict[str, float]] = defaultdict(dict)
    if also.strip():
        table = list(csv.reader(io.StringIO(also)))
        head = table[0]
        for r in table[1:]:
            if len(r) == len(head) and r[head.index("time")]:
                at = seconds(r[head.index("time")])
                for name, cell in zip(head, r):
                    if name != "time" and cell != "" and math.isfinite(at):
                        try:
                            rows[round(at, 3)][name] = float(cell)
                        except ValueError:
                            pass
    for at, column, value in samples:
        rows[round(at, 3)][column] = value
    columns = sorted({c for r in rows.values() for c in r})
    lines = [",".join(["time", *columns])]
    for at in sorted(rows):
        lines.append(",".join([f"{at:.3f}", *(repr(rows[at][c]) if c in rows[at] else "" for c in columns)]))
    return "\n".join(lines) + "\n"
