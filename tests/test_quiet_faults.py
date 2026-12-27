"""Faults that move no reading far: a service that asks more, writes more, never gives back, stands still now and then, or answers wrongly."""
import json
import sys
from pathlib import Path

import pytest

from ingest.anything.assemble import read_any
from secant_court import court, detect, signs, telemetry
from secant_court.paths import Span, follow
from secant_court.said import Said, listen

ROOT = Path(__file__).resolve().parents[1]
SYSTEMS = ROOT / "SECANT_RESEARCH/reconstructed_incidents/systems"
SINCE, LENGTH = 100.0, 200


def _spans(asks: int = 1, stands_still=(), wrong_answer: bool = False) -> list[Span]:
    """front and side both ask store once a request; from SINCE on front asks it `asks` times, and in some requests store stands still."""
    found = []
    for i in range(LENGTH):
        later = i >= SINCE
        for asker, shift in (("front", 0.0), ("side", 0.5)):
            t, trace = i + shift + 0.002, f"{asker}{i}"
            for k in range(asks if later and asker == "front" else 1):
                own = 0.5 if later and i in stands_still else 0.004
                found.append(Span(trace, "store", t, own, 200, f"s{k}", "f"))
                t += own + 0.001
            found.append(Span(trace, asker, i + shift, t - i - shift + 0.001, 500 if later and wrong_answer else 200, "f", ""))
    return found


def test_more_calls_in_one_request_point_at_the_one_that_asks():
    ways = follow(_spans(asks=2), SINCE)
    assert ways["front"].asks == pytest.approx(0.693, abs=0.01) and ways["store"].asks == ways["side"].asks == 0.0


def test_a_second_try_after_a_failure_is_no_more_asking():
    spans = _spans()
    for i in range(int(SINCE), LENGTH):
        spans += [Span(f"front{i}", "store", i + 0.0005, 0.001, 500, "s9", "f")]
    assert follow(spans, SINCE)["front"].asks == 0.0


def test_requests_that_stand_still_point_at_the_service_and_one_alone_is_chance():
    assert follow(_spans(stands_still=(120, 150, 180)), SINCE)["store"].stalls > 0.5
    assert follow(_spans(stands_still=(120,)), SINCE)["front"].stalls == 0.0


def test_a_short_burst_of_slow_requests_is_a_hiccup_and_no_service_that_stands_still():
    assert follow(_spans(stands_still=(103, 104, 105)), SINCE)["store"].stalls == 0.0
    assert follow(_spans(stands_still=(103, 104, 185)), SINCE)["store"].stalls > 0.5


def test_a_quiet_sign_never_makes_an_answer_certain_that_was_not_certain_without_it(monkeypatch):
    def row(**sign: float) -> list[float]:
        return [sign.get(n.replace(" ", "_"), 0.0) for n in signs.NAMES]
    moves = {n: [telemetry.Move("requests", 0.0, 0.0, 0.0, 0.0, None, False)] for n in ("shop", "geo")}
    monkeypatch.setattr(telemetry, "speaks", lambda *_: True)
    for plain, sure in ((0.5, False), (1.0, True)):
        rows = {"shop": row(failures_begin_here=plain, stands_still=1.0), "geo": row()}
        monkeypatch.setattr(telemetry, "signs", lambda *_, rows=rows: rows)
        first = telemetry.order(moves)[0]
        assert first.node == "shop" and first.belief >= signs.sure_from() and first.sure is sure


def test_failures_of_several_askers_after_an_answer_point_at_the_one_that_answered():
    ways = follow(_spans(wrong_answer=True), SINCE)
    assert ways["store"].spoils == 1.0 and ways["front"].spoils == 0.0
    assert {asker for asker, _, _ in ways["store"].after} == {"front", "side"}


def test_a_service_that_writes_far_more_without_trouble_is_heard():
    lines = [(float(t), "shop", "INFO", "order placed", 3) for t in range(LENGTH)] + [(float(t), "geo", "WARN", "refresh again", 1 if t < SINCE else 60) for t in range(LENGTH)]
    said = listen(lines, SINCE, {"shop", "geo"})
    assert said["geo"].louder > 2 and not said["geo"].trouble and ("shop" not in said or not said["shop"].louder)


def _readings(**series) -> telemetry.Telemetry:
    return telemetry.Telemetry([float(i) for i in range(40)], {name.replace("__", "_"): [f(i) for i in range(40)] for name, f in series.items()})


def _grows(node: str, t: telemetry.Telemetry) -> float:
    return signs.grows_at(telemetry.levels(t, 20.0)[node])


def test_memory_that_is_never_given_back_is_seen_and_a_step_or_an_old_drift_is_not():
    wobble = lambda i: 0.1 * (i % 3)
    t = _readings(cart__mem=lambda i: 100 + wobble(i) + 3 * max(i - 20, 0), shop__mem=lambda i: 100 + wobble(i) + 30 * (i >= 20), geo__mem=lambda i: 100 + wobble(i) + 2 * i)
    assert _grows("cart", t) > signs.GROWS and _grows("shop", t) == _grows("geo", t) == 0.0


def _sign(rows: dict[str, list[float]], node: str, name: str) -> float:
    return rows[node][signs.NAMES.index(name)]


def test_what_a_flooded_service_shows_is_explained_by_the_one_that_floods_it():
    t = _readings(front__cpu=lambda i: 1.0, side__cpu=lambda i: 1.0, store__mem=lambda i: 100 + 0.1 * (i % 3) + 3 * max(i - 20, 0))
    moves = telemetry.levels(t, 20.0)
    alone = signs.signs(moves, None, {}, follow(_spans(), SINCE))
    flooded = signs.signs(moves, None, {}, follow(_spans(asks=3), SINCE))
    assert _sign(alone, "store", "memory keeps growing") == 1.0 and _sign(flooded, "store", "memory keeps growing") == 0.0
    assert _sign(flooded, "front", "a request asks more") == 1.0 and _sign(flooded, "store", "asked by one that asks differently") == 1.0


def test_nothing_quiet_counts_while_a_service_is_silent():
    t = _readings(store__mem=lambda i: 100 + 0.1 * (i % 3) + 3 * max(i - 20, 0), gone__cpu=lambda i: 1.0 + 0.01 * (i % 3) if i < 20 else None)
    rows = signs.signs(telemetry.levels(t, 20.0), None, {}, {})
    assert _sign(rows, "gone", "silent") > 0.5 and _sign(rows, "store", "memory keeps growing") == 0.0


def _csv(grows: bool) -> str:
    rows = [f"{i},{100 + 0.1 * (i % 3) + (0.9 * max(i - 20, 0) if grows else 0)},{1 + 0.01 * (i % 4)}" for i in range(48)]
    return "\n".join(["time,cart_mem,shop_cpu", *rows])


def test_without_an_alert_a_quiet_fault_gets_its_moment_and_a_calm_system_none():
    found = detect.quiet(_csv(True), [], [])
    assert found and found.node == "cart" and found.measure == "memory" and 16 <= found.at <= 28
    assert detect.quiet(_csv(False), [], []) is None and detect.quiet("time,cart_mem\n1,2\n", [], []) is None


def test_a_line_that_says_how_often_it_was_written_keeps_its_count_and_the_loud_service_is_named_without_an_alert(tmp_path):
    sys.path.insert(0, str(ROOT / "SECANT_RESEARCH/ingestion"))
    import formats
    folder = next(f for f in sorted(SYSTEMS.iterdir()) if f.name.endswith("_log_spam"))
    truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
    made = formats.write_all(folder, tmp_path / "made")["otlp"]
    (made / "alertmanager.json").unlink()
    out = read_any(made, tmp_path / "evidence")
    kept = [json.loads(x) for x in (Path(out) / "logs.jsonl").read_text(encoding="utf-8").splitlines()]
    assert max(x.get("count", 1) for x in kept if x["node"] == truth["node"]) > 100
    answer = court.investigate(out)
    assert answer["root"] == f"service:{truth['node']}" and answer["confidence"] < 0.7
    assert "times as many lines as before" in json.dumps(answer)


def test_a_clear_rise_is_not_overruled_by_memory_that_drifts_elsewhere_or_by_a_service_that_writes_more():
    drift = lambda i: 100 + 0.1 * (i % 3) + 1.5 * max(i - 20, 0)
    clear = telemetry.levels(_readings(cart__cpu=lambda i: 1 + 0.01 * (i % 3) + 4 * (i >= 20), shop__mem=drift), 20.0)
    small = telemetry.levels(_readings(cart__cpu=lambda i: 1 + 0.01 * (i % 3), shop__mem=drift), 20.0)
    loud = {"shop": Said(louder=2.0)}
    assert not telemetry.speaks(clear) and not telemetry.speaks(clear, loud)
    assert telemetry.speaks(small) and telemetry.order(clear, loud)[0].node == "cart" and telemetry.order(small)[0].node == "shop"
