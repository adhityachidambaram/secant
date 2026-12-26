"""Readings of services over time: they point to a place, support a suspect, and never convict."""
from __future__ import annotations

import csv
import json
import random
from datetime import datetime, timedelta, timezone

import pytest

from agent.graph import run_secant
from bench import rcaeval
from bench.scenarios import forge, services
from secant_court import court, signs, telemetry
from secant_court.case import STRONG
from tools.evidence_folder import load_bundle


def _alone(folder, data, since, **alert):
    folder.mkdir()
    (folder / "telemetry.csv").write_text((data / "data.csv").read_text(encoding="utf-8"), encoding="utf-8")
    at = datetime.fromtimestamp(since, timezone.utc).replace(tzinfo=None)
    (folder / "alert.json").write_text(json.dumps(dict(id="slow", node="shop", metric="latency", kind="other", day=str(at.date()), fired_at=(at + timedelta(minutes=5)).isoformat(),
                                                       started_at=at.isoformat(), **alert)), encoding="utf-8")
    return folder


@pytest.mark.parametrize("fault", services.FAULTS)
def test_every_fault_type_is_read_and_ranked(tmp_path, fault):
    for seed in range(4):
        services.build(tmp_path / "SIM", seed, fault, run=seed)
    result = rcaeval.run(tmp_path / "SIM")
    assert result["cases"] == 4 and result["scores"]["all"]["secant"]["ac3"] == 1.0 and result["scores"][fault]["chance"]["ac1"] == 0.1


def test_the_other_file_layouts_of_the_data_give_the_same_answer(tmp_path):
    folder, service = services.build(tmp_path / "SIM", 3, "cpu")
    first, since = rcaeval.load(folder)
    with (folder / "data.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    flat = tmp_path / "flat" / f"re1ob_{service}_cpu_1"
    flat.mkdir(parents=True)
    (flat / "inject_time.txt").write_text(f"{since}\n")
    (flat / "metrics.json").write_text(json.dumps({k: [[float(r["time"]), float(r[k])] for r in rows] for k in rows[0] if k != "time"}))
    assert rcaeval.cases(tmp_path / "flat") == [(flat, service, "cpu")]
    second, _ = rcaeval.load(flat)
    assert [r.node for r in telemetry.rank(first, since)] == [r.node for r in telemetry.rank(second, since)] and second.series.keys() == first.series.keys()


def test_the_simple_readings_are_taken_where_an_archive_has_both(tmp_path):
    folder, _ = services.build(tmp_path / "SIM", 3, "cpu")
    expected, _ = rcaeval.load(folder)
    (folder / "data.csv").rename(folder / "simple_data.csv")
    (folder / "data.csv").write_text("time,shop_container-cpu-user-seconds-total\n1,2\n")
    assert rcaeval.load(folder)[0].series.keys() == expected.series.keys()


def test_rows_without_a_time_and_a_second_time_column_are_no_readings(tmp_path):
    folder, _ = services.build(tmp_path / "SIM", 3, "cpu")
    clean, since = rcaeval.load(folder)
    with (folder / "data.csv").open(encoding="utf-8", newline="") as f:
        head, *rows = csv.reader(f)
    with (folder / "data.csv").open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([[*head, "time"], *([*r, r[head.index("time")]] for r in rows), ["" if name == "time" else 1 for name in [*head, "time"]]])
    untidy, _ = rcaeval.load(folder)
    assert untidy.series.keys() == clean.series.keys() and untidy.times == clean.times
    assert telemetry.rank(untidy, since) == telemetry.rank(clean, since)


def test_the_baseline_gets_what_its_authors_feed_it():
    readings = {"a_latency-50": [1.0, 2.0] * 1000, "a_latency-90": [1.0, 2.0] * 1000, "b_cpu": [5.0] * 1000 + [5.0, 9.0] * 500, "c_mem": [None, 3e6, None, 4e6] * 500,
                "d_load": [0.3, 0.1 + 0.2] * 500 + [0.3, 0.4] * 500}
    fed = rcaeval.as_published(telemetry.Telemetry([float(i) for i in range(2000)], readings), 1000)
    assert fed.times == [float(i) for i in range(400, 1600)] and fed.series.keys() == {"a_latency-90", "c_mem", "d_load"}
    assert fed.series["c_mem"][:5] == [4.0, 3.0, 3.0, 4.0, 4.0]
    assert telemetry.baro(fed, 1000)[-1] == "d"


def test_every_setting_of_the_limits_is_tried_and_the_engine_keeps_its_own(tmp_path):
    folder, service = services.build(tmp_path / "SIM", 3, "cpu")
    before = [getattr(telemetry, name) for name in rcaeval.LIMITS]
    assert rcaeval._tried((folder, service, "cpu")) == [True] * len(rcaeval.SETTINGS)
    assert [getattr(telemetry, name) for name in rcaeval.LIMITS] == before and tuple(before) in rcaeval.SETTINGS


def test_limits_are_chosen_without_the_service_they_are_tried_on():
    n = len(rcaeval.SETTINGS)
    only_the_first, all_but_the_first = [i == 0 for i in range(n)], [i > 0 for i in range(n)]
    held = rcaeval._held_out([(None, service, "loss") for service in "abc"], [only_the_first, all_but_the_first, all_but_the_first])
    assert held["by_service"] == dict(a=0.0, b=round((n - 1) / n, 2), c=round((n - 1) / n, 2))


def test_one_spike_is_no_fault_and_a_constant_reading_may_wobble():
    rng, times = random.Random(1), list(range(200))
    calm = [1 + rng.gauss(0, 0.01) for _ in times]
    spiky, steady = calm.copy(), [5.0] * 200
    spiky[150], steady[160:] = 90.0, [5.01] * 40
    found = telemetry.rank(telemetry.Telemetry(times, dict(a_cpu=spiky, b_mem=steady, c_cpu=[v * (3 if i >= 120 else 1) for i, v in enumerate(calm)])), 100)
    assert [(r.node, bool(r.out)) for r in found][0] == ("c", True) and not any(r.out for r in found[1:]) and found[0].since == 120


def _system(**levels):
    """Readings of a small system, one a second: 300 before the incident and 300 after it. A value is (usual level, times that level since then)."""
    rng = random.Random(4)
    return telemetry.Telemetry(list(range(600)), {name.replace("__", "_").replace("p50", "latency-50").replace("p90", "latency-90"): [usual * (times if i >= 300 else 1) * rng.gauss(1, 0.02) for i in range(600)]
                                                  for name, (usual, times) in levels.items()})


@pytest.mark.parametrize("fault, levels", [
    ("lost packets slow the callers more than the node that loses them", dict(shop__p90=(80, 5), basket__p90=(8, 10), prices__p90=(3, 1.55), ads__p90=(3.4, 1.2), prices__cpu=(5, 0.8), shop__cpu=(9, 0.8))),
    ("a busy node slows its callers more than itself", dict(shop__p90=(80, 30), prices__p90=(3, 12), prices__cpu=(5, 9), ads__p90=(2, 1.5), shop__cpu=(9, 0.9))),
    ("a delay is largest where it happens", dict(shop__p90=(80, 5), basket__p90=(8, 12), prices__p90=(3, 60), ads__p90=(2, 1.6))),
    ("a database has no waiting time of its own", dict(shop__p90=(80, 5), basket__p90=(8, 12), prices__connections=(20, 5), prices__cpu=(4, 1.1))),
    ("nothing rose by a third", dict(shop__p90=(80, 1.02), prices__p90=(3, 1.3), basket__p90=(8, 1.01), shop__cpu=(9, 1.01))),
    ("the services it calls get slower with it, and are normally faster", dict(shop__p90=(80, 3), prices__p90=(20, 48), stock__p90=(4, 22), routes__p90=(9, 11))),
    ("its typical requests rise more than the slowest ones of the shop", dict(shop__p50=(80, 1.05), shop__p90=(300, 3.5), prices__p50=(190, 4), prices__p90=(440, 2.2))),
    ("an idle node wakes up beside it", dict(prices__cpu=(47, 1.42), idle__cpu=(0.1, 1.6), shop__cpu=(30, 1.1), prices__p90=(900, 1.5))),
    ("only the slowest requests of a quicker node rise", dict(shop__p90=(80, 4), prices__p50=(10, 5), prices__p90=(25, 12), ads__p50=(1, 1.02), ads__p90=(3, 1.8))),
])
def test_the_node_that_holds_the_fault_is_told_from_those_that_suffer(fault, levels):
    assert telemetry.rank(_system(**levels), 300)[0].node == "prices", fault


def test_errors_out_of_nothing_are_passed_on_and_name_nobody():
    t = _system(prices__p90=(3, 4), shop__p90=(80, 1.1))
    t.series["gate_error"] = [0.0] * 300 + [2.0] * 300
    found = telemetry.rank(t, 300)
    assert {r.node for r in found[:2]} == {"prices", "gate"} and not found[0].sure and "error went from 0 to 2" in [r.move.text for r in found]


def test_where_failures_are_reported_the_one_that_fails_most_without_waiting_leads():
    t = _system(prices__p90=(3, 1.02), basket__p90=(8, 9), shop__p90=(80, 1.5))
    t.series.update({"prices_error": [0.0] * 300 + [20.0] * 300, "basket_error": [0.0] * 300 + [5.0] * 300, "shop_error": [0.0] * 300 + [5.0] * 300})
    first = telemetry.rank(t, 300)[0]
    assert (first.node, first.move.text, first.own) == ("prices", "error went from 0 to 20", False)
    assert telemetry.order_by_rule(telemetry.levels(t, 300))[0].node == "basket"


def test_without_failures_the_learned_signs_change_nothing():
    t = _system(shop__p90=(80, 30), prices__p90=(3, 12), prices__cpu=(5, 9), ads__p90=(2, 1.5))
    t.series["shop_error"] = [0.0] * 600
    assert telemetry.rank(t, 300) == telemetry.order_by_rule(telemetry.levels(t, 300))


def test_every_sign_has_a_learned_weight_and_counts_alike_in_any_unit():
    t = _system(prices__p90=(3, 4), shop__p90=(80, 1.6))
    t.series["shop_error"] = [0.0] * 300 + [2.0] * 300
    other = telemetry.Telemetry(t.times, {name: [v * 1000 for v in values] for name, values in t.series.items()})
    one, two = (signs.signs(telemetry.levels(x, 300)) for x in (t, other))
    assert len(signs.weights()) == len(signs.NAMES) == len(one["shop"])
    assert all(row == pytest.approx(two[node], abs=1e-6) for node, row in one.items())


def test_a_burst_at_the_end_does_not_outrank_a_lasting_rise():
    t = _system(prices__cpu=(5, 2), ads__cpu=(5, 1))
    t.series["ads_cpu"][580:] = [60.0] * 20
    assert telemetry.rank(t, 300)[0].node == "prices"


def test_a_queue_that_was_always_empty_leads_when_it_fills():
    t = _system(shop__p90=(80, 3), shop__cpu=(9, 1))
    t.series["worker_queue"] = [0.0] * 300 + [500.0] * 300
    first = telemetry.rank(t, 300)[0]
    assert first.node == "worker" and first.own and first.move.text == "queue went from 0 to 500"


def test_an_incident_with_only_telemetry_names_a_place_and_stays_below_high(tmp_path):
    data, service = services.build(tmp_path / "SIM", 8, "mem")
    folder = _alone(tmp_path / "e", data, 1_700_000_300)
    answer = court.investigate(folder)
    assert (answer["root"], answer["band"], answer["calibrated_p"]) == (f"service:{service}", "MEDIUM", None)
    assert not answer["closure"]["passed"] and any("not why" in m for m in answer["missing_evidence"])
    package, _, _ = run_secant(load_bundle(folder), level=2)
    assert package.gate_status == "pending_human_approval" and package.diagnosis.confidence_band.value != "HIGH"


def test_a_dependencys_own_readings_support_it_but_do_not_convict(tmp_path):
    key = forge.build(tmp_path / "inc", 5, "gcp_degradation")
    region = key["cause"].split(":")[1]
    without = court.investigate(tmp_path / "inc")
    runs = json.loads((tmp_path / "inc" / "runs.json").read_text())
    first = min(r["start"] for r in runs if r["status"] != "SUCCESS" and r["day"] == json.loads((tmp_path / "inc" / "alert.json").read_text())["day"])
    rng, start = random.Random(2), datetime.fromisoformat(first) - timedelta(hours=4)
    with (tmp_path / "inc" / "telemetry.csv").open("w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["time", f"{region}_net-errors", "other_cpu"])
        out.writerows([(start + timedelta(minutes=i)).isoformat(), rng.gauss(5, 0.2) + (40 if i > 230 else 0), rng.gauss(0.5, 0.01)] for i in range(300))
    answer = court.investigate(tmp_path / "inc")
    assert answer["root"] == without["root"] == key["cause"]
    outcome, why = answer["suspects"][key["cause"]]["tests"]["T10"]
    assert outcome == "SUPPORTS" and "before the first failure" in why and "T10" not in STRONG


def test_an_unreadable_file_is_reported_and_costs_nothing_else(tmp_path):
    key = forge.build(tmp_path / "inc", 5, "sql_change")
    (tmp_path / "inc" / "telemetry.csv").write_text("a,b\n1,2\n")
    answer = court.investigate(tmp_path / "inc")
    assert answer["root"] == key["cause"] and any("telemetry.csv could not be read" in f for f in answer["injection_flags"])


def test_a_service_that_swings_by_itself_is_not_blamed_for_its_next_swing():
    rng, times = random.Random(5), list(range(600))
    swinging = [10 * (2 if (i // 40) % 3 == 0 else 1) * rng.gauss(1, 0.02) for i in times]
    calm = [10 * rng.gauss(1, 0.02) for _ in times]
    assert not any(r.rise for r in telemetry.rank(telemetry.Telemetry(times, dict(prices_cpu=swinging, shop_cpu=calm)), 480))
    risen = [v * (8 if i >= 480 else 1) for i, v in enumerate(swinging)]
    first = telemetry.rank(telemetry.Telemetry(times, dict(prices_cpu=risen, shop_cpu=calm)), 480)[0]
    assert first.node == "prices" and first.rise


@pytest.mark.parametrize("jumps, alone", [(dict(prices=9), "prices"), (dict(prices=9, basket=8), None), ({}, None)])
def test_a_short_jump_points_to_a_service_only_when_it_is_the_only_one(jumps, alone):
    rng = random.Random(6)
    t = telemetry.Telemetry(list(range(600)), {f"{n}_cpu": [5 * (jumps.get(n, 1) if 310 <= i < 312 else 1) * rng.gauss(1, 0.02) for i in range(600)] for n in ("shop", "prices", "basket")})
    assert signs.jumped_alone(telemetry.levels(t, 300)) == alone


def test_new_weights_give_the_engine_another_mark(tmp_path, monkeypatch):
    file, mark = tmp_path / "signs.json", court._fingerprint.__wrapped__
    file.write_bytes(signs.FILE.read_bytes())
    monkeypatch.setattr(signs, "FILE", file)
    before = mark()
    file.write_text(json.dumps(json.loads(file.read_text(encoding="utf-8")) | {"sure_from": 0.5}), encoding="utf-8")
    assert mark() != before
