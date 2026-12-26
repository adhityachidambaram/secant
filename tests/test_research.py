"""The research folder keeps its own rules: records stay grounded, the levels stay apart, and scenarios of one origin stay in one part."""
from __future__ import annotations

import importlib.util
import json
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent / "SECANT_RESEARCH"


def _load(path: str):
    spec = importlib.util.spec_from_file_location(path.replace("/", "_").removesuffix(".py"), ROOT / path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _rows(name: str) -> list[dict]:
    return [json.loads(x) for x in (ROOT / name).read_text(encoding="utf-8").splitlines()]


@pytest.fixture(scope="module")
def run() -> tuple[dict, dict]:
    times = [float(i) for i in range(50)]
    table = {"time": times} | {f"{n}_{m}": [1.0 + (i % 3) / 10 + (5.0 if n == "db" and i >= 25 else 0.0) for i in range(50)] for n in ("db", "web", "auth") for m in ("cpu", "latency-50")}
    return table, dict(run="x_1", kind="x", node="db", also=[], fault_on=25.0, fault_off=45.0)


def test_a_record_needs_a_known_class_and_a_source():
    schema = _load("schemas/incident.py")
    record = _rows("normalised_incidents.jsonl")[0]
    schema.Incident.model_validate(record)
    for field, value in (("source_url", ""), ("evidence_level", 9), ("incident_date", "2019-13-40"), ("failure_class", "bad_luck")):
        with pytest.raises(ValueError):
            schema.Incident.model_validate(record | {field: value})


def test_every_record_says_that_no_raw_telemetry_was_published():
    assert all(r["evidence_level"] in (1, 2, 3) and "raw metrics" in r["missing_evidence"] for r in _rows("normalised_incidents.jsonl"))


def test_variations_are_repeatable_and_leave_the_original_alone(run):
    vary, (table, truth) = _load("synthetic_scenarios/vary.py"), run
    before = json.dumps(table)
    for how in vary.CHANGES.values():
        assert how(table, truth, random.Random(3)) == how(table, truth, random.Random(3))
    assert json.dumps(table) == before


def test_hiding_the_faulty_service_takes_all_its_readings_away(run):
    vary, (table, truth) = _load("synthetic_scenarios/vary.py"), run
    out, _, override = vary.hidden(table, truth, random.Random(1))
    assert override == {"answerable": False} and "db" not in vary.nodes(out)


def test_renaming_moves_the_answer_with_the_name(run):
    vary, (table, truth) = _load("synthetic_scenarios/vary.py"), run
    out, setting, override = vary.renamed(table, truth, random.Random(1))
    assert override["node"] == setting["names"]["db"] and out[f"{override['node']}_cpu"] == table["db_cpu"]


def test_no_scenario_shares_a_part_with_another_origin():
    part = {r["scenario_id"]: r["part"] for r in _rows("reconstruction_manifest.jsonl")}
    for r in _rows("synthetic_scenario_manifest.jsonl"):
        parents = {part[p] for p in r.get("parents", [])}
        assert not parents or parents == {r["part"]} or r["part"].startswith("set aside")


def test_scenarios_are_never_called_historical():
    for name, level in (("reconstruction_manifest.jsonl", 5), ("synthetic_scenario_manifest.jsonl", 6)):
        assert all(r["evidence_level"] == level and "seed" in json.dumps(r) and r["reproduce"] for r in _rows(name))
