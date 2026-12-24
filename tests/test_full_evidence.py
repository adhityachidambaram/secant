"""Full-evidence folders: the loader, multi-step replay, and the rules that stop a confident wrong answer."""
import json
from pathlib import Path

import pytest

from agent.graph import run_secant
from bench.scenarios import forge, outages, redteam
from secant_court import court
from secant_court.health import seasonal_abnormal
from secant_court.replay import run_sql
from secant_court.status import normalise
from tools.evidence_folder import from_folder, load_bundle

KEYS = json.loads(Path("tests/full_bundle_keys.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", sorted(KEYS))
def test_shipped_full_bundle_is_settled_and_waits_for_a_person(name):
    package, _, _ = run_secant(load_bundle(Path("bundles") / name), level=2)
    assert package.court["root"] in KEYS[name]["accept"]
    assert package.diagnosis.confidence_band.value in ("MEDIUM", "HIGH")
    assert package.gate_status.value == "pending_human_approval"
    assert package.remediation_recommendation.rollback_plan


def test_no_answer_key_inside_a_bundle():
    assert not list(Path("bundles").rglob("*key*"))


@pytest.mark.parametrize("named", ["../elsewhere", "C:/Windows", "missing"])
def test_json_bundle_cannot_point_outside_its_directory(tmp_path, named):
    data = json.loads(Path("bundles/sample_05_weak_evidence.json").read_text(encoding="utf-8")) | {"court_folder": named}
    (tmp_path / "elsewhere").mkdir()
    (tmp_path / "elsewhere" / "alert.json").write_text("{}")
    home = tmp_path / "home"
    home.mkdir()
    (home / "b.json").write_text(json.dumps(data))
    bundle = load_bundle(home / "b.json")
    assert bundle.court_folder is None and "court_folder_refused" in bundle.unrecognised_fields()


def test_change_in_an_early_sql_step_is_replayed_through_to_the_report(tmp_path):
    key = outages.build(tmp_path / "i", 1, "facebook_video")
    pkg = court.investigate(tmp_path / "i")
    assert pkg["root"] in key["accept"] and pkg["suspects"][pkg["root"]]["tests"]["T5"][0] == "SUPPORTS"


def test_stored_sql_cannot_read_other_files(tmp_path):
    outages.build(tmp_path / "i", 1, "uber_commission")
    b = court.Bundle(tmp_path / "i")
    value, err = run_sql(b, "SELECT * FROM read_text('README.md')", outages.BAD)
    assert value is None and err


def test_skipped_run_is_a_consequence_not_a_suspect(tmp_path):
    assert (normalise("upstream_failed"), normalise("succeeded"), normalise("Error")) == ("SKIPPED", "SUCCESS", "FAILED")
    seed = next(s for s in range(1, 20) if outages.build(tmp_path / "i", s, "circleci_stats") and "UPSTREAM_FAILED" in (tmp_path / "i" / "runs.json").read_text())
    key = outages.build(tmp_path / "i", seed, "circleci_stats")
    assert court.investigate(tmp_path / "i")["root"] in key["accept"]


def test_borderline_level_is_unsure_never_normal():
    level = {d: 100 + (i * 7919 % 11 - 5) for i, d in enumerate(outages.DAYS)}
    day = outages.BAD
    assert seasonal_abnormal(level | {day: 100}, day) is False
    assert seasonal_abnormal(level | {day: 40}, day)
    assert None in {seasonal_abnormal(level | {day: v}, day) for v in range(60, 100)}


@pytest.mark.parametrize("seed", [3, 4, 5, 6])
def test_nearby_change_without_a_mechanism_never_settles(tmp_path, seed):
    key = outages.build(tmp_path / "i", seed, "silent_parser")
    pkg = court.investigate(tmp_path / "i")
    assert pkg["root"] in key["accept"] or pkg["band"] == "LOW"


def test_commit_that_copies_the_error_does_not_explain_a_sibling_it_cannot_reach(tmp_path):
    import random
    key = forge.build(tmp_path / "i", 5, "real_aws")
    redteam.attack(tmp_path / "i", key, "misleading_commit", random.Random(1))
    assert court.investigate(tmp_path / "i")["root"] == key["cause"]


def test_missing_metrics_never_read_as_healthy(tmp_path):
    forge.build(tmp_path / "i", 11, "real_retry_dupes")
    thin = from_folder(tmp_path / "i").model_copy(update={"court_folder": None})
    package, _, _ = run_secant(thin)
    assert package.diagnosis.confidence_band.value == "LOW"


@pytest.mark.parametrize("case", outages.HELD)
def test_held_out_outage_is_right_or_unsure(tmp_path, case):
    key = outages.build(tmp_path / "i", 1, case)
    pkg = court.investigate(tmp_path / "i")
    assert pkg["root"] in key["accept"] or pkg["band"] == "LOW"
