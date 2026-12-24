"""The benchmark itself: its statistics, its leakage guards, and that it scores what really happened."""
from __future__ import annotations

import json
from math import isclose

import pytest

from bench import models, stats, suite, train_belief
from secant_court import belief, court


def test_the_statistics_match_known_values():
    low, high = stats.wilson(8, 10)
    assert (round(low, 3), round(high, 3)) == (0.490, 0.943)
    assert stats.mcnemar(1, 9) == pytest.approx(2 * 11 / 1024) and stats.mcnemar(0, 0) == 1.0
    assert isclose(stats.brier([(1.0, True), (0.5, False)]), 0.125) and isclose(stats.calibration_error([(0.9, True), (0.9, False)]), 0.4)
    same = [dict(f=i % 3, hit=1) for i in range(12)]
    assert stats.cluster_bootstrap(same, lambda r: r["f"], lambda rs: sum(r["hit"] for r in rs) / len(rs), rounds=50) == (1.0, 1.0)


def test_families_resampled_together_give_a_wider_interval():
    rows = [dict(f=f, hit=int(f < 5)) for f in range(10) for _ in range(20)]
    low, high = stats.cluster_bootstrap(rows, lambda r: r["f"], lambda rs: sum(r["hit"] for r in rs) / len(rs))
    assert high - low > 2 * (stats.wilson(100, 200)[1] - stats.wilson(100, 200)[0])


@pytest.fixture(scope="module")
def scored(tmp_path_factory):
    out = tmp_path_factory.mktemp("bench")
    suite.build(out / "inc", 77, ["false_alarms", "weak_evidence"], 1)
    result = suite.score(out / "inc", detail=True)
    return out, result


def test_a_run_is_scored_against_its_own_answer_key(scored):
    out, result = scored
    assert result["summary"]["all"]["n"] == len(json.loads((out / "inc" / "index.json").read_text())["incidents"]) and result["summary"]["all"]["crashes"] == 0
    assert all(r["right"] == (r["verdict"] == "FALSE_ALARM") for r in result["rows"] if r["false_alarm"])
    assert not any("key" in p.name or "index" in p.name for p in (out / "inc").glob("*/*")), "the answer key is never inside an evidence folder"


def test_the_same_seed_gives_the_same_incidents(scored, tmp_path):
    out, _ = scored
    suite.build(tmp_path / "again", 77, ["false_alarms", "weak_evidence"], 1)
    for a in sorted((out / "inc").glob("*/changes.json")):
        assert a.read_bytes() == (tmp_path / "again" / a.parent.name / a.name).read_bytes()


def test_a_comparison_counts_only_the_incidents_where_the_two_differ(scored):
    _, result = scored
    worse = json.loads(json.dumps(result))
    worse["rows"][0].update(right=False, settled=True)
    found = suite.compare(worse, result)["right"]
    assert (found["only_first"], found["only_second"]) == (0, int(result["rows"][0]["right"]))


def test_strict_scoring_names_what_must_never_happen(scored):
    rows = scored[1]["rows"]
    assert suite.unacceptable(rows) == []
    spoiled = {**rows[0], "settled": True, "right": False, "crash": "KeyError: 'x'"}
    assert [line.split(": ")[1].split(",")[0] for line in suite.unacceptable([*rows, spoiled])] == ["settled_wrong", "crash"]


def test_no_family_is_judged_by_a_model_that_has_seen_it(monkeypatch):
    seen: list[tuple[set, str]] = []
    monkeypatch.setattr(train_belief, "fit", lambda rows: {r["family"] for r in rows})
    monkeypatch.setattr(train_belief, "predict", lambda model, r: seen.append((model, r["family"])))
    train_belief.out_of_family([dict(family=f"f{i % 23}", features={}, want=[]) for i in range(80)])
    assert len(seen) == 80 and all(family not in model for model, family in seen)


def test_the_fit_finds_the_weights_that_made_the_data():
    import numpy as np
    rng, true = np.random.default_rng(3), np.array([-0.5, 2.0, -1.5])
    rows = [dict(features={}, want=[]) for _ in range(400)]
    for r in rows:
        for i in range(5):
            v = [1.0, *rng.normal(size=2)]
            r["features"][f"s{i}"] = v
            if rng.random() < 1 / (1 + np.exp(-true @ v)):
                r["want"].append(f"s{i}")
    assert np.abs(train_belief.fit(rows) - true).max() < 0.25


def test_the_saved_belief_fits_the_engine(tmp_path):
    from bench.scenarios import forge
    model = json.loads(belief.FILE.read_text())
    assert model["names"] == list(belief.NAMES) and len(model["weights"]) == len(belief.NAMES)
    forge.build(tmp_path / "strong", 11, "sql_change")
    forge.build(tmp_path / "weak", 11, "data_quality", weak=True)
    strong, weak = court.investigate(tmp_path / "strong"), court.investigate(tmp_path / "weak")
    assert strong["band"] != "LOW" and strong["suspect_set"] is None and strong["calibrated_p"] > 0.8
    assert weak["band"] == "LOW" and weak["root"] in weak["suspect_set"]["names"] and all(0 <= s["p"] <= 1 for s in weak["suspects"].values())


@pytest.mark.parametrize("text, answer", [("ANSWER change:ab1-234 CONFIDENCE 70", ("change:ab1-234", 0.7)), ("I think ANSWER: load_x (CONFIDENCE 90%)", ("job:load_x", 0.9)),
                                          ("ANSWER UNSURE", ("UNSURE", None)), ("ab1-234, 55", ("change:ab1-234", 0.55)), ("", ("NO_ANSWER", None)), (None, ("NO_ANSWER", None))])
def test_a_models_answer_is_read_leniently(text, answer):
    assert models._parse(text, {"ab1-234": "change:ab1-234", "load_x": "job:load_x", "x": "job:x"}) == answer


def test_the_detection_table_shows_luck_beside_skill(monkeypatch):
    from bench import detection
    monkeypatch.setattr(detection, "ProcessPoolExecutor", _InOneProcess)
    monkeypatch.setattr(detection, "KINDS", {"g": dict(noise=0.0005, weekly=0.0, growth=0.0, may_grow=False)})
    monkeypatch.setattr(detection, "DETECTORS", {"always": lambda s, d, g: True, "secant": detection.secant})
    rows = {(r["detector"], r["fault"]): r for r in detection.run(5, 6)}
    assert rows["always", "slow drift (0.2% a day)"]["alarm_without_the_fault"] == 1.0 and rows["always", "none"]["false_alarms_per_100_days"] == 100
    assert rows["secant", "slow drift (0.2% a day)"]["seen"] == 1.0 and rows["secant", "none"]["false_alarms_per_100_days"] < 2


class _InOneProcess:
    def __init__(self, *_): ...
    def __enter__(self): return self
    def __exit__(self, *_): ...
    def map(self, work, jobs, chunksize=1): return map(work, jobs)
