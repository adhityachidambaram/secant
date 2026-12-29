"""Tracing and monitoring exports, untidy bundles, and what becomes of every file.

The recordings in reconstructed_incidents/systems are written again in the formats real tools export (SECANT_RESEARCH/ingestion/formats.py); reading
them back must give the engine the same requests and readings. SECANT_RESEARCH/ingestion/measure.py does this for every recording; here a few
are checked, together with every kind of untidiness the messy bundle holds."""
from __future__ import annotations

import csv
import io
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "SECANT_RESEARCH/ingestion"))

import formats  # noqa: E402
from ingest.anything import spans as readers  # noqa: E402
from ingest.anything.assemble import read_any  # noqa: E402
from ingest.anything.sources import CORRUPTED, IRRELEVANT, MANUAL, PROCESSED, UNSUPPORTED, open_all  # noqa: E402
from ingest.anything.times import moment  # noqa: E402

SYSTEMS = ROOT / "SECANT_RESEARCH/reconstructed_incidents/systems"
ONE = next(f for f in sorted(SYSTEMS.iterdir()) if f.name.endswith("_crashes"))


def _requests(spans: list[dict]) -> Counter:
    return Counter((s["service"], s["start"], s["seconds"], s["status"]) for s in spans)


@pytest.fixture(scope="module")
def written(tmp_path_factory) -> dict[str, Path]:
    return formats.write_all(ONE, tmp_path_factory.mktemp("formats"))


@pytest.mark.parametrize("name", ["otlp", "jaeger", "zipkin"])
def test_every_request_comes_back_exactly_from_each_tracing_format(written, name):
    want = [json.loads(x) for x in (ONE / "traces.jsonl").read_text(encoding="utf-8").splitlines()]
    found = open_all(written[name])
    assert _requests(found.spans) == _requests(want)
    assert len({s["trace"] for s in found.spans}) == len({s["trace"] for s in want})


def test_every_reading_comes_back_from_a_prometheus_scrape(written):
    want = list(csv.DictReader((ONE / "telemetry.csv").open(encoding="utf-8")))
    back = list(csv.DictReader(io.StringIO(readers.readings_csv(open_all(written["otlp"]).samples))))
    assert len(back) == len(want)
    for a, b in zip(want, back):
        assert float(a["time"]) == pytest.approx(float(b["time"]), abs=1e-3)
        assert {k: float(v) for k, v in a.items() if k != "time" and v != ""} == {k: float(v) for k, v in b.items() if k != "time" and v != ""}


def test_nanoseconds_since_1970_are_read_without_losing_digits():
    assert readers._seconds("1798310606550000001", 1e9) == 1798310606.55
    one = dict(resourceSpans=[dict(resource=dict(attributes=[dict(key="service.name", value=dict(stringValue="a"))]),
                                   scopeSpans=[dict(spans=[dict(traceId="t", spanId="s", startTimeUnixNano="1798310606550000000", endTimeUnixNano="1798310606550123000")])])])
    assert readers.spans_in(one)[1][0]["seconds"] == 0.000123


def test_an_error_without_a_status_number_counts_as_500_and_a_child_keeps_its_parent():
    otlp = dict(resourceSpans=[dict(resource=dict(attributes=[dict(key="service.name", value=dict(stringValue="pay"))]),
                                    scopeSpans=[dict(spans=[dict(traceId="t", spanId="b", parentSpanId="a", startTimeUnixNano="1", endTimeUnixNano="2", status=dict(code=2))])])])
    got = readers.spans_in(otlp)[1][0]
    assert (got["status"], got["parent"]) == (500, "a")
    jaeger = dict(data=[dict(traceID="t", processes=dict(p1=dict(serviceName="pay")), spans=[dict(traceID="t", spanID="b", processID="p1", startTime=1, duration=5,
                                                                                                   references=[dict(refType="CHILD_OF", spanID="a")], tags=[dict(key="error", value=True)])])])
    got = readers.spans_in(jaeger)[1][0]
    assert (got["status"], got["parent"], got["service"]) == (500, "a", "pay")


def test_the_answer_of_the_prometheus_api_becomes_readings():
    answer = dict(status="success", data=dict(resultType="matrix", result=[dict(metric=dict(__name__="http_errors_total", job="pay"), values=[[1798310606, "3"], [1798310607, "5"]])]))
    assert readers.prometheus_json(answer) == [(1798310607.0, "pay_http-errors", 2.0)]  # a counter: what is read is how fast it rose


@pytest.fixture(scope="module")
def messy(tmp_path_factory) -> tuple[Path, dict]:
    bundle = formats.messy(ONE, tmp_path_factory.mktemp("messy") / "bundle")
    found = open_all(bundle)
    return bundle, found


def _status(found, name: str) -> str:
    return found.files[name]["status"]


def test_a_file_is_read_by_what_it_holds_and_not_by_its_name(messy):
    _, found = messy
    assert found.files["copy_of_screenshot_notes.txt"]["kind"] == "OpenTelemetry"  # a trace export called notes
    assert found.files["dashboard.json"]["kind"] == "prometheus"  # a scrape called JSON
    assert found.files["app.log"]["kind"] == "json" and _status(found, "app.log") == PROCESSED  # compressed, called plain text


def test_the_same_content_twice_is_read_once_and_the_same_request_in_two_formats_counts_once(messy):
    _, found = messy
    assert _status(found, "screenshot_notes.txt") == IRRELEVANT and "same content" in found.files["screenshot_notes.txt"]["note"]
    want = len((ONE / "traces.jsonl").read_text(encoding="utf-8").splitlines())
    assert len(found.spans) == want and found.repeated_spans == 400  # the Zipkin and Jaeger copies inside the archive repeat 200 requests each


def test_damaged_binary_unknown_empty_and_code_files_each_have_their_own_status(messy):
    _, found = messy
    assert _status(found, "traces_partial.json") == CORRUPTED
    assert _status(found, "core.dump") == UNSUPPORTED
    assert _status(found, "events.avro") == CORRUPTED and "Avro" in found.files["events.avro"]["note"]  # a header and nothing after it
    assert _status(found, "empty.log") == IRRELEVANT
    assert _status(found, "restart.sh") == MANUAL


def test_every_file_in_the_bundle_and_in_its_archives_is_in_the_manifest(messy):
    bundle, found = messy
    on_disk = {p.relative_to(bundle).as_posix() for p in bundle.rglob("*") if p.is_file()}
    assert on_disk <= set(found.files)
    statuses = {f["status"] for f in found.files.values()}
    assert statuses <= {PROCESSED, "partially processed", CORRUPTED, UNSUPPORTED, IRRELEVANT, MANUAL}
    inside = {n for n in found.files if n.startswith("support_bundle.tgz//")}
    assert {"support_bundle.tgz//support/jaeger.json", "support_bundle.tgz//support/inner.zip", "support_bundle.tgz//support/inner.zip//zipkin/spans.json"} <= inside


def test_archive_entries_that_leave_the_bundle_or_point_elsewhere_are_never_read(messy, tmp_path):
    bundle, found = messy
    for name in ("support_bundle.tgz///abs/path.json", "support_bundle.tgz//support/inner.zip//../../etc/escape.txt", "support_bundle.tgz//support/passwd"):
        assert _status(found, name) == MANUAL
    assert not any(p.name in ("escape.txt", "passwd") for p in bundle.parent.rglob("*"))  # nothing was unpacked to disk


def test_archives_nested_too_deep_and_archives_that_unpack_to_too_much_are_left_to_a_person(messy):
    _, found = messy
    assert _status(found, "deep.zip//level4.zip//level3.zip//level2.zip") == MANUAL
    assert _status(found, "small.zip") == MANUAL and "too large" in found.files["small.zip"]["note"]


def test_a_damaged_archive_is_corrupted_and_the_rest_of_the_bundle_is_still_read(tmp_path):
    (tmp_path / "broken.tar.gz").write_bytes(b"\x1f\x8b" + b"not really" * 10)
    (tmp_path / "half.zip").write_bytes(b"PK\x03\x04" + b"\0" * 40)
    (tmp_path / "zipkin.json").write_text(json.dumps(formats.zipkin([dict(trace="t", service="a", start=1798310606.5, seconds=0.1, status=200)])), encoding="utf-8")
    found = open_all(tmp_path)
    assert _status(found, "broken.tar.gz") == CORRUPTED and _status(found, "half.zip") == CORRUPTED
    assert len(found.spans) == 1


def test_times_written_on_another_clock_land_on_the_same_utc_moment():
    assert moment("2026-12-27T00:13:26.550000+05:30") == moment("2026-12-26T18:43:26.55Z") == moment(1798310606.55)


def test_a_raw_bundle_of_traces_metrics_logs_and_an_alert_becomes_a_service_incident(written, tmp_path):
    out = read_any(written["jaeger"], tmp_path / "evidence")
    alert = json.loads((out / "alert.json").read_text(encoding="utf-8"))
    truth = json.loads((ONE / "truth.json").read_text(encoding="utf-8"))
    assert alert["kind"] == "service" and moment(alert["started_at"]) == moment(truth["fault_on"])[:19]
    assert json.loads((out / "jobs.json").read_text(encoding="utf-8")) == {} and json.loads((out / "runs.json").read_text(encoding="utf-8")) == []
    assert len((out / "traces.jsonl").read_text(encoding="utf-8").splitlines()) == len((ONE / "traces.jsonl").read_text(encoding="utf-8").splitlines())
    listed = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert listed["statuses"]["processed"] == 4 and listed["spans"] > 0 and listed["readings"] > 0


def test_a_prometheus_scrape_without_timestamps_takes_the_time_it_names():
    text = "# scraped at 2026-12-26T18:43:26Z\n# TYPE up gauge\nup{job=\"pay\"} 1\n"
    assert readers.prometheus_text(text, 1798310606.0) == [(1798310606.0, "pay_up", 1.0)]


def test_ini_settings_that_start_with_a_bracket_stay_settings(tmp_path):
    (tmp_path / "app.conf").write_text("[database]\npool = 10\n", encoding="utf-8")
    (tmp_path / "logs.log").write_text("2026-12-26T18:43:26Z ERROR pay timeout\n", encoding="utf-8")
    found = open_all(tmp_path)
    assert found.settings["app.conf"].startswith("[database]") and _status(found, "app.conf") == PROCESSED


@pytest.fixture
def small_limits(monkeypatch):
    """The limits of a large bundle, at a size a test can make: files over 200 kB are streamed and 20 kB of lines are kept."""
    from ingest.anything import sources, stream
    monkeypatch.setattr(sources, "LARGEST", 200_000)
    monkeypatch.setattr(stream, "KEPT_BYTES", 20_000)
    monkeypatch.setattr(stream, "IMPORTANT_BYTES", 8_000)
    monkeypatch.setattr(stream, "INDEX_EVERY", 10_000)


def test_a_file_too_large_to_hold_is_streamed_whole_requests_are_kept_and_the_manifest_says_so(small_limits, tmp_path):
    formats.large("requests", tmp_path / "spans.jsonl", 600_000, SYSTEMS)
    found = open_all(tmp_path)
    entry = found.files["spans.jsonl"]
    every = [json.loads(x) for x in (tmp_path / "spans.jsonl").read_text(encoding="utf-8").splitlines()]
    assert entry["status"] == "partially processed" and entry["lines_read"] == len(every) and entry["kept_one_in"] > 1
    per_trace = Counter(s["trace"] for s in every)
    kept = Counter(s["trace"] for s in found.spans)
    assert kept and all(kept[t] == per_trace[t] for t in kept)  # a request is kept with all its spans or not at all
    assert len(entry["index"]) > 10 and all(e["time"] for e in entry["index"])


def test_warnings_and_errors_are_kept_before_ordinary_lines(small_limits, tmp_path):
    lines = [f"2026-12-26T18:{i // 60 % 60:02d}:{i % 60:02d}Z INFO  shop served /items/{i}" for i in range(6000)]
    lines[4321] = "2026-12-26T19:12:01Z ERROR pay connection refused by ledger"
    (tmp_path / "app.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    found = open_all(tmp_path)
    assert found.files["app.log"]["status"] == "partially processed"
    assert any("connection refused by ledger" in text for text, _ in found.texts)


def test_an_alert_a_change_and_the_runs_among_many_log_lines_are_all_kept(small_limits, tmp_path):
    line = lambda i, kind, **data: dict(id=f"ev-{i:06d}", type=kind, time=f"2026-12-26T{i // 3600:02d}:{i // 60 % 60:02d}:{i % 60:02d}Z", data=data)
    every = [line(i, "log.written", job="load", level="INFO", message=f"read part {i} of the file") for i in range(8000)]
    rare = {i: line(i, "job.run.finished", job=f"job_{i % 7}", state="SUCCESS", rows=1000 + i) for i in range(5, 8000, 400)}
    rare[4321] = line(4321, "change.merged", change="c1", author="someone", files=["load.sql"])
    rare[7777] = line(7777, "alert.fired", title="the report is too low", node="report")
    for i, record in rare.items():
        every[i] = record
    (tmp_path / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in every), encoding="utf-8")
    from ingest.anything.stream import read_large
    body, what = read_large(tmp_path / "events.jsonl")
    kept = [json.loads(x) for x in body.splitlines()]
    assert [e for e in kept if e["type"] != "log.written"] == [rare[i] for i in sorted(rare)]
    assert what["kept_one_in"] > 1 and what["lines_read"] == 8000 and len(body) <= 20_000


def test_the_reader_stays_small_when_every_line_is_of_another_kind(small_limits, tmp_path):
    from ingest.anything.stream import read_large
    word = lambda i: "".join(chr(97 + i // 26 ** k % 26) for k in range(4))
    (tmp_path / "app.log").write_text("".join(f"{word(i)} met {word(i * 7)}\n" for i in range(20000)), encoding="utf-8")
    body, what = read_large(tmp_path / "app.log")
    assert 0 < len(body) <= 20_000 and what["lines_read"] == 20000


@pytest.mark.parametrize("indent", [None, 1])
def test_one_json_document_too_large_to_hold_is_left_to_a_person(small_limits, tmp_path, indent):
    (tmp_path / "export.json").write_text(json.dumps({"data": [{"traceID": f"t{i}", "spans": [], "processes": {}} for i in range(9000)]}, indent=indent), encoding="utf-8")
    entry = open_all(tmp_path).files["export.json"]
    assert entry["status"] == "needs a person" and "one record a line" in entry["note"]


def test_a_line_longer_than_all_that_may_be_kept_ends_the_reading_and_not_the_memory(small_limits, tmp_path):
    from ingest.anything.stream import read_large
    (tmp_path / "dump.log").write_bytes(b"x" * 300_000 + b"\n2026-12-26T18:00:00Z INFO shop started\n")
    body, _ = read_large(tmp_path / "dump.log")
    assert len(body) <= 20_100 and b"shop started" in body


def test_a_time_range_is_read_again_in_full_from_the_index(small_limits, tmp_path):
    from ingest.anything.stream import read_large, read_range
    lines = [f"2026-12-26T{10 + i // 3600:02d}:{i // 60 % 60:02d}:{i % 60:02d}Z INFO  shop served /items/{i}" for i in range(20000)]
    (tmp_path / "app.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    _, what = read_large(tmp_path / "app.log")
    window = read_range(tmp_path / "app.log", what["index"], "2026-12-26T12:00:00", "2026-12-26T12:09:59").decode().splitlines()
    assert window == [x for x in lines if "T12:0" in x]


def test_a_small_archive_that_unpacks_past_the_limit_is_streamed_when_it_is_one_packed_file(small_limits, tmp_path):
    import gzip
    text = "".join(f"2026-12-26T18:00:{i % 60:02d}Z WARN shop slow /items/{i}\n" for i in range(30000))
    (tmp_path / "app.log.gz").write_bytes(gzip.compress(text.encode()))
    assert (tmp_path / "app.log.gz").stat().st_size < 200_000
    found = open_all(tmp_path)
    assert found.files["app.log.gz"]["status"] == "partially processed" and found.files["app.log.gz"]["lines_read"] == 30000


def test_requests_and_records_written_as_avro_are_read_with_their_own_schema(tmp_path):
    import fastavro
    want = [json.loads(x) for x in (ONE / "traces.jsonl").read_text(encoding="utf-8").splitlines()]
    schema = fastavro.parse_schema(dict(type="record", name="Span", fields=[dict(name="trace", type="string"), dict(name="service", type="string"), dict(name="start", type="double"),
                                                                           dict(name="seconds", type="double"), dict(name="status", type="int")]))
    with (tmp_path / "export.bin").open("wb") as f:  # a misleading name: the content says Avro
        fastavro.writer(f, schema, want)
    found = open_all(tmp_path)
    assert found.files["export.bin"]["status"] == PROCESSED and _requests(found.spans) == _requests(want)


def test_an_avro_file_too_large_to_hold_is_read_record_by_record_and_thinned(small_limits, tmp_path, monkeypatch):
    import fastavro
    from ingest.anything import stream
    monkeypatch.setattr(stream, "MOST_RECORDS", 1000)
    schema = fastavro.parse_schema(dict(type="record", name="Line", fields=[dict(name="time", type="string"), dict(name="service", type="string"), dict(name="level", type="string"), dict(name="message", type="string")]))
    rows = ({"time": f"2026-12-26T18:{i // 60 % 60:02d}:{i % 60:02d}Z", "service": "shop", "level": "INFO", "message": f"served /items/{i}"} for i in range(20000))
    with (tmp_path / "logs.avro").open("wb") as f:
        fastavro.writer(f, schema, rows)
    found = open_all(tmp_path)
    entry = found.files["logs.avro"]
    assert entry["status"] == "partially processed" and entry["records_read"] == 20000 and entry["kept_one_in"] > 1
