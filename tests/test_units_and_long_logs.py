"""Auditor A9 and B8: numbers with their units, and logs with more lines than are kept."""
import pytest

from ingest.anything.lines import a_share_of_every_kind
from ingest.anything.meaning import number


@pytest.mark.parametrize("said,value", [("1.5M", 1.5e6), ("2k", 2e3), ("3GB", 3e9), ("512MB", 512e6), ("2Gi", 2 ** 31), ("250ms", .25), ("0.25s", .25), ("12,5", 12.5), ("1.234,56", 1234.56), ("(500)", -500), ("3 lakh", 3e5),
                                        ("1,234", 1234), ("1,234.5", 1234.5), ("$1,234.50", 1234.5), ("1,23,456.50", 123456.5), ("12%", .12), ("12 rows", 12), ("5B", 5), ("-4", -4), ("2026-12-21", None), ("(soon)", None)])
def test_a_number_and_its_unit(said, value):
    assert number(said) == (None if value is None else pytest.approx(value))


def line(second, node, level, msg, **more):
    return dict(ts=f"2026-12-21T{second // 3600:02d}:{second // 60 % 60:02d}:{second % 60:02d}", node=node, level=level, msg=msg, **more)


def test_a_noisy_line_does_not_push_out_the_rare_ones_or_the_time_before():
    noise = [line(s, "web", "WARN", f"slow render of page {s}") for s in range(0, 7200)]
    rare = [line(4000 + s, "pay", "ERROR", f"pool exhausted after {s} tries") for s in range(0, 200, 10)] + [line(60, "pay", "INFO", "started")]
    log = sorted(noise + rare, key=lambda e: e["ts"])
    kept = a_share_of_every_kind(log, 500, "2026-12-21T01:00:00")
    assert len(kept) <= 500 and [e["ts"] for e in kept] == sorted(e["ts"] for e in kept)
    assert sum(e["node"] == "pay" for e in kept) == 21
    for before in (True, False):
        assert sum(e.get("count", 1) for e in kept if e["node"] == "web" and (e["ts"] < "2026-12-21T01:00:00") == before) == 3600


def test_a_line_that_already_counts_for_several_keeps_its_count():
    log = [line(s, "web", "INFO", "tick", count=3) for s in range(40)]
    assert sum(e["count"] for e in a_share_of_every_kind(log, 10, "2026-12-22T00:00:00")) == 120


def test_a_short_log_stays_as_it_is():
    log = [line(s, "web", "INFO", "tick") for s in range(10)]
    assert a_share_of_every_kind(log, 10, "2026-12-21T00:00:05") is log
