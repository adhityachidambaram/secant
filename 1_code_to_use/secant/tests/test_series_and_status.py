"""Auditor A6, A7, B7: readings that differ in a label, counters, and requests whose failure is written as a word."""
import pytest

from ingest.anything import spans


def text(*rows, kind="counter", name="http_requests_total"):
    return f"# TYPE {name} {kind}\n" + "\n".join(f"{name}{{{labels}}} {value} {at * 1000}" for labels, value, at in rows)


def columns(samples):
    out = {}
    for at, name, value in samples:
        out.setdefault(name, []).append((at, round(value, 6)))
    return out


def test_failed_requests_do_not_disappear_behind_the_good_ones():
    rows = [(f'service="pay",code="{c}"', v, t) for t, bad, good in ((100, 0, 0), (110, 10, 1000), (120, 510, 1500)) for c, v in (("500", bad), ("200", good))]
    got = columns(spans.prometheus_text(text(*rows)))
    assert got["pay_http-requests"] == [(110, 101.0), (120, 100.0)] and got["pay_http-errors"] == [(110, 1.0), (120, 50.0)]


def test_an_error_series_that_shows_up_later_rose_from_nothing():
    rows = [('service="pay",code="200"', 100 * k, 100 + 10 * k) for k in range(4)] + [('service="pay",code="503"', 40, 120), ('service="pay",code="503"', 80, 130)]
    assert columns(spans.prometheus_text(text(*rows)))["pay_http-errors"] == [(110, 0.0), (120, 4.0), (130, 4.0)]


def test_a_counter_that_starts_anew_is_no_fall():
    rows = [('service="pay"', v, 100 + 10 * k) for k, v in enumerate((1000, 1100, 1200, 50, 150))]
    assert columns(spans.prometheus_text(text(*rows)))["pay_http-requests"] == [(110, 10.0), (120, 10.0), (130, 5.0), (140, 10.0)]


def test_a_level_called_total_stays_a_level():
    rows = [('service="pay"', v, 100 + 10 * k) for k, v in enumerate((5, 7, 4, 6, 3, 8, 2, 9))]
    assert [v for _, v in columns(spans.prometheus_text(text(*rows)))["pay_http-requests"]] == [5, 7, 4, 6, 3, 8, 2, 9]


def test_a_level_by_core_shows_its_highest():
    rows = [(f'service="pay",cpu="{c}"', v, 100) for c, v in ((0, .2), (1, .9), (2, .4))]
    assert spans.prometheus_text(text(*rows, kind="gauge", name="cpu_usage")) == [(100.0, "pay_cpu-usage", .9)]


def test_a_histogram_says_the_mean_time():
    said = "# TYPE request_seconds histogram\n" + "\n".join(f'request_seconds_{p}{{service="pay"{x}}} {v} {t}000' for t, s, n in ((100, 0, 0), (110, 5, 50), (120, 65, 90))
                                                           for p, x, v in (("bucket", ',le="1"', n), ("bucket", ',le="+Inf"', n), ("sum", "", s), ("count", "", n)))
    got = columns(spans.prometheus_text(said))
    assert got == {"pay_latency": [(110, .1), (120, 1.5)], "pay_requests": [(110, 5.0), (120, 4.0)]}


@pytest.mark.parametrize("word,code", [("ERROR", 500), ("DEADLINE_EXCEEDED", 504), ("Unavailable", 503), ("OK", 200), ("unset", 200), ("NOT_FOUND", 200), (200, 200), (503, 503)])
def test_a_status_in_words(word, code):
    assert spans._plain([dict(trace="t", service="a", start=1.0, duration_ms=5, status=word)])[0]["status"] == code


@pytest.mark.parametrize("key,value,code", [("http.status_code", "200", 500), ("rpc.grpc.status_code", "0", 500), ("rpc.grpc.status_code", "14", 503), ("http.status_code", "404", 404)])
def test_an_error_mark_wins_over_a_good_reply(key, value, code):
    span = dict(traceId="1", spanId="2", startTimeUnixNano="1000000000", endTimeUnixNano="2000000000", status=dict(code=2), attributes=[dict(key=key, value=dict(intValue=value))])
    said = dict(resourceSpans=[dict(resource=dict(attributes=[dict(key="service.name", value=dict(stringValue="a"))]), scopeSpans=[dict(spans=[span])])])
    assert spans.spans_in(said)[1][0]["status"] == code
