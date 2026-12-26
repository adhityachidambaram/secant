"""Write a recorded system again in the formats that real tools export, and in the untidy ways real bundles arrive.

A recording (traces.jsonl, telemetry.csv, logs.jsonl) is written as an OpenTelemetry (OTLP JSON) export, a Jaeger API answer, a Zipkin v2 list and a
Prometheus scrape. Reading these back must give the engine the same requests and readings as the recording itself; test_bundle_formats.py and
measure.py check that. messy() adds what real bundles hold: misleading names, damage, duplicates, other time zones, archives inside archives,
and archive entries that try to leave the bundle."""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import tarfile
from decimal import Decimal
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path


def _id(*parts: object, n: int = 16) -> str:
    return hashlib.sha256("/".join(map(str, parts)).encode()).hexdigest()[:n]


def _nanos(seconds: float) -> int:
    return int(Decimal(repr(seconds)) * 10**9)


def _micros(seconds: float) -> int:
    return int((Decimal(repr(seconds)) * 10**6).to_integral_value())


def _spans(folder: Path) -> list[dict]:
    return [json.loads(x) for x in (folder / "traces.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


def otlp(spans: list[dict]) -> dict:
    by: dict[str, list] = {}
    for i, s in enumerate(spans):
        by.setdefault(s["service"], []).append(dict(traceId=_id(s["trace"], n=32), spanId=_id(s["trace"], i), name="request",
                                                    startTimeUnixNano=str(_nanos(s["start"])), endTimeUnixNano=str(_nanos(s["start"]) + _nanos(s["seconds"])),
                                                    attributes=[dict(key="http.response.status_code", value=dict(intValue=str(s["status"])))],
                                                    status=dict(code=2 if s["status"] >= 500 else 0)))
    return dict(resourceSpans=[dict(resource=dict(attributes=[dict(key="service.name", value=dict(stringValue=name))]), scopeSpans=[dict(scope=dict(name="testbed"), spans=got)])
                               for name, got in by.items()])


def jaeger(spans: list[dict]) -> dict:
    traces: dict[str, dict] = {}
    for i, s in enumerate(spans):
        t = traces.setdefault(s["trace"], dict(traceID=_id(s["trace"], n=32), spans=[], processes={}))
        p = next((k for k, v in t["processes"].items() if v["serviceName"] == s["service"]), None) or f"p{len(t['processes']) + 1}"
        t["processes"][p] = dict(serviceName=s["service"], tags=[])
        t["spans"].append(dict(traceID=t["traceID"], spanID=_id(s["trace"], i), operationName="request", references=[], startTime=_micros(s["start"]), duration=_micros(s["seconds"]),
                               processID=p, tags=[dict(key="http.status_code", type="int64", value=s["status"])] + ([dict(key="error", type="bool", value=True)] if s["status"] >= 500 else [])))
    return dict(data=list(traces.values()), total=0, limit=0, offset=0, errors=None)


def zipkin(spans: list[dict]) -> list[dict]:
    return [dict(traceId=_id(s["trace"], n=32), id=_id(s["trace"], i), name="request", timestamp=_micros(s["start"]), duration=_micros(s["seconds"]),
                 localEndpoint=dict(serviceName=s["service"]), tags={"http.status_code": str(s["status"]), **({"error": str(s["status"])} if s["status"] >= 500 else {})})
            for i, s in enumerate(spans)]


def prometheus(folder: Path) -> str:
    """One scrape per row of telemetry.csv, each sample with its timestamp in milliseconds, as remote-read dumps and promtool export write them."""
    rows = list(csv.reader((folder / "telemetry.csv").open(encoding="utf-8")))
    head, out, typed = rows[0], [], set()
    for r in rows[1:]:
        at = round(float(r[0]) * 1000)
        for name, cell in zip(head[1:], r[1:]):
            if cell == "":
                continue
            node, _, measure = name.rpartition("_")
            metric = measure.replace("-", "_")
            if metric not in typed:
                out.append(f"# TYPE {metric} gauge")
                typed.add(metric)
            out.append(f'{metric}{{service="{node}",namespace="prod"}} {cell} {at}')
    return "\n".join(out) + "\n"


def alertmanager(folder: Path) -> dict:
    """The webhook Alertmanager sends when an alert starts: the time the fault began, and the service that the users reach first. It names no cause."""
    truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
    entry = truth["system"]["names"][0]
    began = datetime.fromtimestamp(truth["fault_on"], timezone.utc).isoformat().replace("+00:00", "Z")
    return dict(receiver="oncall", status="firing", version="4", groupKey="{}:{alertname=\"ErrorsOrSlowness\"}",
                alerts=[dict(status="firing", labels=dict(alertname="ErrorsOrSlowness", service=entry, severity="page"),
                             annotations=dict(summary=f"{entry}: requests are failing or slow"), startsAt=began, endsAt="0001-01-01T00:00:00Z")])


def write_all(folder: Path, out: Path) -> dict[str, Path]:
    """The four formats of one recording, each in a folder of its own with the recording's logs and the alert that was raised."""
    spans, made = _spans(folder), {}
    for name, content in (("otlp", json.dumps(otlp(spans))), ("jaeger", json.dumps(jaeger(spans))), ("zipkin", json.dumps(zipkin(spans)))):
        made[name] = out / name
        made[name].mkdir(parents=True, exist_ok=True)
        (made[name] / f"{name}_export.json").write_text(content, encoding="utf-8")
        (made[name] / "metrics.prom").write_text(prometheus(folder), encoding="utf-8")
        (made[name] / "logs.jsonl").write_text((folder / "logs.jsonl").read_text(encoding="utf-8"), encoding="utf-8")
        (made[name] / "alertmanager.json").write_text(json.dumps(alertmanager(folder)), encoding="utf-8")
    return made


def _ist(seconds: float) -> str:
    return datetime.fromtimestamp(seconds, timezone(timedelta(hours=5, minutes=30))).isoformat()


def messy(folder: Path, out: Path) -> Path:
    """One untidy bundle from one recording. What each file is meant to test is in the name of the function that checks it."""
    spans = _spans(folder)
    out.mkdir(parents=True, exist_ok=True)
    otlp_text = json.dumps(otlp(spans))
    (out / "screenshot_notes.txt").write_text(otlp_text, encoding="utf-8")  # a trace export under a misleading name
    (out / "webhook.json").write_text(json.dumps(alertmanager(folder)), encoding="utf-8")
    (out / "dashboard.json").write_text(prometheus(folder), encoding="utf-8")  # a scrape that calls itself JSON
    (out / "app.log").write_bytes(gzip.compress((folder / "logs.jsonl").read_bytes()))  # compressed, though the name says plain text
    (out / "copy_of_screenshot_notes.txt").write_text(otlp_text, encoding="utf-8")  # the same export twice
    (out / "traces_partial.json").write_text(otlp_text[: len(otlp_text) // 2], encoding="utf-8")  # cut off half way
    (out / "core.dump").write_bytes(bytes(range(256)) * 8)  # not text
    (out / "events.avro").write_bytes(b"Obj\x01" + b"\x00" * 64)  # a format that needs a package
    (out / "restart.sh").write_text("rm -rf / # never run\n", encoding="utf-8")  # a script, never run
    (out / "empty.log").write_text("", encoding="utf-8")
    lines = [f"{_ist(s['start'])} ERROR {s['service']} request failed with {s['status']}" for s in spans if s["status"] >= 500][:50]
    (out / "oncall_ist.log").write_text("\n".join(lines) + "\n", encoding="utf-8")  # written on India's clock, with its offset
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as z:
        z.writestr("zipkin/spans.json", json.dumps(zipkin(spans[:200])))
        z.writestr("../../etc/escape.txt", "outside")  # a name that tries to leave the bundle
    tar = io.BytesIO()
    with tarfile.open(fileobj=tar, mode="w:gz") as t:
        for name, data in (("support/inner.zip", inner.getvalue()), ("support/jaeger.json", json.dumps(jaeger(spans[:200])).encode()), ("/abs/path.json", b"{}")):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))
        link = tarfile.TarInfo("support/passwd")
        link.type, link.linkname = tarfile.SYMTYPE, "/etc/passwd"
        t.addfile(link)
    (out / "support_bundle.tgz").write_bytes(tar.getvalue())
    deep = b"leaf"
    for level in range(5):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr(f"level{level}.zip" if level else "leaf.log", deep)
        deep = buf.getvalue()
    (out / "deep.zip").write_bytes(deep)  # archives five deep
    bomb = io.BytesIO()
    with zipfile.ZipFile(bomb, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("zeros.log", b"\0" * 210_000_000)  # 210 MB of nothing in a few hundred kB
    (out / "small.zip").write_bytes(bomb.getvalue())
    return out


def large(shape: str, out: Path, size: int, systems: Path) -> Path:
    """A file of `size` bytes or a little more, made of the recordings over and over, each copy later in time and with its own request ids.
    shape: requests (one span a line, JSON) or lines (a text log, one line a record, about 1 in 50 a warning or error)."""
    folders = sorted(f for f in systems.iterdir() if (f / "traces.jsonl").exists())
    written, copy = 0, 0
    with out.open("w", encoding="utf-8") as f:
        while written < size:
            for folder in folders:
                shift = copy * 86_400.0
                if shape == "requests":
                    for x in (folder / "traces.jsonl").read_text(encoding="utf-8").splitlines():
                        s = json.loads(x)
                        line = json.dumps(dict(s, trace=f"{folder.name}-{copy}-{s['trace']}", start=round(s["start"] + shift, 3))) + "\n"
                        written += f.write(line)
                else:
                    for x in (folder / "logs.jsonl").read_text(encoding="utf-8").splitlines():
                        r = json.loads(x)
                        at = datetime.fromtimestamp(r["time"] + shift, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
                        for n in range(int(r.get("count") or 1)):
                            written += f.write(f"{at} {r['level']:5} {r['service']} {r['message']}\n")
                    for i in range(60):
                        written += f.write(f"{datetime.fromtimestamp(1798300000 + shift + i, timezone.utc).isoformat()} INFO  {folder.name} request served in {i % 17} ms path=/api/v1/items/{i}\n")
                if written >= size:
                    break
            copy += 1
    return out
