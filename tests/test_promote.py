"""Phase 10: learned weights go live only through the gate, and come back by rollback."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "SECANT_RESEARCH/benchmarking")]

import promote  # noqa: E402
from secant_court.signs import NAMES  # noqa: E402

BEGINS = NAMES.index("failures begin here")


def _rows(n: int = 40, seed_from: int = 5000) -> list[dict]:
    out = []
    for i in range(n):
        good, other = [0.0] * len(NAMES), [0.0] * len(NAMES)
        good[BEGINS], other[NAMES.index("blamed")] = 1.0, 1.0
        out.append(dict(case=f"s{seed_from + i}_bug", kind="bug", source="systems", has="all", right=["a"], rule=["b", "a"], speaks=True, failing=True, signs=dict(a=good, b=other)))
    return out


@pytest.fixture
def live(tmp_path, monkeypatch):
    shipped = json.loads((ROOT / "secant_court/signs.json").read_text(encoding="utf-8"))
    (tmp_path / "signs.json").write_text(json.dumps(shipped), encoding="utf-8")
    monkeypatch.setattr(promote, "LIVE", tmp_path / "signs.json")
    monkeypatch.setattr(promote, "KEPT", tmp_path / "signs.champion.json")
    return tmp_path, shipped


def _candidate(tmp_path, shipped, change: dict) -> Path:
    file = tmp_path / "candidate.json"
    file.write_text(json.dumps({**shipped, "weights": {**shipped["weights"], **change}}), encoding="utf-8")
    return file


def test_a_candidate_as_good_as_the_champion_may_be_promoted_and_rolled_back(live):
    tmp, shipped = live
    rows = tmp / "rows.json"
    rows.write_text(json.dumps(_rows()), encoding="utf-8")
    cand = _candidate(tmp, shipped, {"blamed": shipped["weights"]["blamed"] * 0.5})
    decision = promote.judge(cand, rows, tmp / "opened.json")
    assert decision["decision"] == "promote"
    (tmp / "decision.json").write_text(json.dumps(decision), encoding="utf-8")
    promote.promote(cand, tmp / "decision.json")
    assert json.loads(promote.LIVE.read_text())["weights"]["blamed"] == shipped["weights"]["blamed"] * 0.5
    promote.rollback()
    assert json.loads(promote.LIVE.read_text()) == shipped


def test_a_candidate_that_is_right_less_often_is_not_promoted(live):
    tmp, shipped = live
    rows = tmp / "rows.json"
    rows.write_text(json.dumps(_rows()), encoding="utf-8")
    cand = _candidate(tmp, shipped, {"failures begin here": -20.0})
    decision = promote.judge(cand, rows, tmp / "opened.json")
    assert decision["decision"] == "keep the champion" and any("right fewer times" in r for r in decision["reasons"])
    (tmp / "decision.json").write_text(json.dumps(decision), encoding="utf-8")
    with pytest.raises(SystemExit):
        promote.promote(cand, tmp / "decision.json")


def test_a_test_that_was_opened_for_an_earlier_decision_cannot_choose_again(live):
    tmp, shipped = live
    rows = tmp / "rows.json"
    rows.write_text(json.dumps(_rows()), encoding="utf-8")
    cand = _candidate(tmp, shipped, {})
    assert promote.judge(cand, rows, tmp / "opened.json")["decision"] == "promote"
    again = promote.judge(cand, rows, tmp / "opened.json")
    assert again["decision"] == "keep the champion" and any("opened before" in r for r in again["reasons"])
