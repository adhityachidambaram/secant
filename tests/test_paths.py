"""Requests as evidence: the service that loses the time, the one where failures begin, the one that is not reached, the one that is refused."""
import json
from datetime import datetime, timezone

import pytest

from secant_court import court, paths, signs, telemetry
from secant_court.paths import Span, follow, span, tells

SINCE = 100.0


def _requests(change=None, parents=False, each=1.0):
    """One request a second through shop, basket and prices, then stock. `change` gets (service, usual own work, usual way back) from SINCE on."""
    found = []
    for i in range(200):
        at, trace, later = float(i) * each, f"r{i}", i * each >= SINCE
        work = lambda name, own, back=0.001, later=later: change(name, own, back) if change and later else (own, back, 200)
        shop_own, _, shop_status = work("shop", 0.010)
        basket_own, basket_back, basket_status = work("basket", 0.005)
        prices_own, prices_back, prices_status = work("prices", 0.020)
        stock_own, stock_back, stock_status = work("stock", 0.008)
        basket_at = at + shop_own
        prices_at = basket_at + basket_own
        reached = prices_status is not None
        prices_end = prices_at + prices_own + prices_back
        failed = not reached or prices_status >= 400
        basket_end = prices_end + 0.001
        stock_at = basket_end + basket_back
        broken = failed or basket_status >= 400
        stock_end = stock_at + stock_own + stock_back
        found.append(Span(trace, "shop", at, (stock_at if broken else stock_end) + 0.001 - at, 502 if broken or stock_status >= 400 else shop_status, "a", ""))
        found.append(Span(trace, "basket", basket_at, basket_end - basket_at, 502 if failed else basket_status, "b", "a"))
        if reached:
            found.append(Span(trace, "prices", prices_at, prices_own, prices_status, "c", "b"))
        if not broken:
            found.append(Span(trace, "stock", stock_at, stock_own, stock_status, "d", "a"))
    return found if parents else [Span(s.trace, s.service, s.start, s.seconds, s.status) for s in found]


@pytest.mark.parametrize("parents", (True, False))
@pytest.mark.parametrize("what, node, change", [
    ("gained", "basket", lambda n, own, back: (own + 0.3 * (n == "basket"), back, 200)),
    ("gained", "stock", lambda n, own, back: (own * (20 if n == "stock" else 1), back, 200)),
    ("late", "prices", lambda n, own, back: (own, back + 0.2 * (n == "prices"), 200)),
    ("begins", "prices", lambda n, own, back: (own, back, 500 if n == "prices" else 200)),
    ("missing", "prices", lambda n, own, back: (own, back, None if n == "prices" else 200)),
    ("refused", "basket", lambda n, own, back: (own, back, 403 if n == "prices" else 200)),
])
def test_requests_show_where_time_and_answers_are_lost(what, node, change, parents):
    ways = follow(_requests(change, parents), SINCE)
    assert max(ways, key=lambda n: getattr(ways[n], what)) == node and getattr(ways[node], what) > 0.8 and tells(ways)


def test_a_calm_system_and_a_short_recording_point_nowhere():
    assert not tells(follow(_requests(), SINCE)) and follow(_requests()[:12], 2.0) == {} == follow([], SINCE) and not tells({})


def test_a_services_calls_to_itself_are_part_of_it():
    spans = [x for i in range(200) for x in (Span(f"r{i}", "shop", i, 0.1, 0, "a"), Span(f"r{i}", "shop", i + 0.01, 0.05, 0, "b", "a"), Span(f"r{i}", "prices", i + 0.02, 0.02, 13 if i >= 100 else 0, "c", "b"))]
    ways = follow(spans, SINCE)
    assert ways["prices"].begins == 1.0 and ways["shop"].begins == 0.0


@pytest.mark.parametrize("record", [{}, dict(trace="a", service="b", start="yesterday", seconds=1), dict(trace="a", service="b", start=1, seconds=-1), dict(trace="a", service="b", start="nan", seconds=1),
                                    dict(trace="", service="b", start=1, seconds=1), dict(trace="a", service="b", start=1, seconds=[1]), dict(trace="a", service="b", start=1, seconds=1, status="odd")])
def test_a_record_that_is_no_span_is_left_out(record):
    assert span(record) is None


def test_times_are_read_as_text_or_seconds():
    text = span(dict(trace="a", service="b", start="2026-12-01T00:00:00Z", seconds="0.5"))
    assert text.start == span(dict(trace="a", service="b", start=text.start, seconds=0.5)).start and (text.status, text.end - text.start) == (0, 0.5)


def test_requests_that_point_somewhere_are_weighed_by_the_learned_signs():
    ways = follow(_requests(lambda n, own, back: (own * (30 if n == "stock" else 1), back, 200)), SINCE)
    ranked = telemetry.rank(None, SINCE, {}, ways)
    assert ranked[0].node == "stock" and ranked[0].belief is not None


def test_an_incident_with_requests_alone_names_a_place_and_skips_broken_records(tmp_path):
    folder = tmp_path / "inc"
    folder.mkdir()
    clock = lambda s: datetime.fromtimestamp(1_700_000_000 + s, timezone.utc).replace(tzinfo=None).isoformat()
    (folder / "alert.json").write_text(json.dumps(dict(id="inc", node="shop", day=clock(0)[:10], fired_at=clock(199), started_at=clock(100), kind="service", summary="orders are slow")), encoding="utf-8")
    (folder / "jobs.json").write_text("{}", encoding="utf-8")
    spans = _requests(lambda n, own, back: (own * (30 if n == "stock" else 1), back, 200))
    (folder / paths.FILE).write_text("not a span\n{}\n" + "".join(json.dumps(dict(trace=s.trace, service=s.service, start=clock(s.start), seconds=s.seconds, status=s.status)) + "\n" for s in spans), encoding="utf-8")
    answer = court.investigate(folder)
    assert answer["root"] == "service:stock" and "2 unreadable span(s) ignored" in answer["injection_flags"]
    assert "of the time that requests lose is lost in its own work" in json.dumps(answer["suspects"]["service:stock"])


def _asked(asker: str, asked: str, fails, start: float, count: int = 40, status: int = 503, reached: bool = False) -> list[Span]:
    """Requests in which `asker` calls `asked`. Those that fail leave no span of the asked service, unless it was reached and refused."""
    out = []
    for i in range(count):
        at, trace, bad = start + i, f"{asker}-{start}-{i}", fails(i)
        out.append(Span(trace, asker, at, 0.1, status if bad else 200, "a"))
        if not bad or reached:
            out.append(Span(trace, asked, at + 0.02, 0.05, status if bad else 200, "b", "a"))
    return out


NEVER, ALWAYS, HALF = (lambda i: False), (lambda i: True), (lambda i: i % 2 == 0)


@pytest.mark.parametrize("till, app, store, named", [
    (ALWAYS, NEVER, "cut", "till"), (ALWAYS, ALWAYS, "shut", "stock"), (HALF, HALF, "shut", "stock")])
def test_the_askers_of_a_service_are_held_against_each_other(till, app, store, named):
    spans = [s for who, fails in (("till", till), ("app", app)) for s in _asked(who, "stock", NEVER, 0) + _asked(who, "stock", fails, 100)]
    ways = follow(spans, 100)
    assert getattr(ways[named], store) == pytest.approx(1.0)
    assert all(getattr(w, store) == 0 for n, w in ways.items() if n != named)


@pytest.mark.parametrize("app, sign, named", [(NEVER, "denied", "till"), (ALWAYS, "closed", "stock")])
def test_a_refusal_is_the_fault_of_the_one_that_differs(app, sign, named):
    spans = [s for who, fails in (("till", ALWAYS), ("app", app)) for s in _asked(who, "stock", NEVER, 0) + _asked(who, "stock", fails, 100, status=401, reached=True)]
    assert getattr(follow(spans, 100)[named], sign) == pytest.approx(1.0)


def test_with_one_asker_only_both_sides_stay_open():
    ways = follow(_asked("till", "stock", NEVER, 0) + _asked("till", "stock", ALWAYS, 100), 100)
    assert ways["stock"].missing == 1.0 and not (ways["stock"].shut or ways["till"].cut)


def test_a_service_that_was_asked_now_and_then_and_is_never_reached_again_is_missed():
    before = _asked("till", "stock", NEVER, 0, 12) + [Span(f"x{i}", "till", 20.0 + i, 0.1, 200, "a") for i in range(40)]
    after = [Span(f"y{i}", "till", 100.0 + i, 0.1, 503 if i % 3 == 0 else 200, "a") for i in range(40)]
    assert follow(before + after, 100)["stock"].missing == 1.0


def test_a_refusal_before_asking_anybody_is_the_services_own_decision():
    chain = lambda start, status: [s for i in range(40) for s in (
        Span(f"{start}-{i}", "till", start + i, 0.1, status, "a"), Span(f"{start}-{i}", "stock", start + i + 0.01, 0.05, status, "b", "a"),
        *([Span(f"{start}-{i}", "prices", start + i + 0.02, 0.01, 200, "c", "b")] if status == 200 else []))]
    refused, broken = follow(chain(0, 200) + chain(100, 401), 100), follow(chain(0, 200) + chain(100, 503), 100)
    assert refused["till"].refused == 1.0 and not refused["prices"].missing
    assert broken["prices"].missing == 1.0 and broken["stock"].in_vain == (("prices", 1.0),)


@pytest.mark.parametrize("alive", [True, False])
def test_a_living_service_that_is_no_longer_asked_speaks_against_its_only_asker(alive):
    ways = follow(_asked("till", "stock", NEVER, 0) + _asked("till", "stock", ALWAYS, 100), 100)
    move = telemetry.Move("cpu", 0.0, 0.1, 0.1, 0.0, None, False)
    gone = telemetry.Move(signs.SILENT, 0.0, 1.0, 0.0, 0.0, None, True)
    rows = signs.signs({"till": [move], "stock": [move] if alive else [move, gone]}, None, None, ways)
    assert rows["till"][signs.NAMES.index("asks a living one in vain")] == (1.0 if alive else 0.0)
