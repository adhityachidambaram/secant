"""How likely is each suspect to be a cause? Learned from built incidents: which test results went with guilt, and how often.

This never names a cause and never moves a band: the tests decide. It answers two questions the rules cannot:
  - how often is an answer like this one right (calibrated_p);
  - when nothing is settled, which names must an engineer look at to have the cause among them in nine cases out of ten (suspect_set, a
    conformal set in the sense of Vovk; Angelopoulos and Bates 2107.07511).
The weights are fitted and checked by bench/train_belief.py on failure families kept apart from the ones it learned from."""
from __future__ import annotations

import json
from functools import lru_cache
from math import exp, log1p
from pathlib import Path

FILE = Path(__file__).with_name("belief.json")
_VERDICTS = ("CONFIRMED", "PLAUSIBLE", "OPEN", "NOT_TESTABLE", "UNPLACED", "SYMPTOM", "CLEARED")
_SUPPORTING = ("T3", "T3n", "T4", "T5", "T6", "T7c", "T7u", "T8", "T9", "LINK")
_ALIVE = ("CONFIRMED", "PLAUSIBLE", "OPEN", "NOT_TESTABLE", "UNPLACED")
NAMES = ("bias", *(f"verdict {v}" for v in _VERDICTS), *(f"{t} supports" for t in _SUPPORTING), "T3 cannot tell", "T5 cannot tell",
         "job", "shared dependency", "named", "named at MEDIUM", "named at HIGH", "named, others alive", "another is confirmed", "others alive", "sources missing",
         "a settled repair needs it too")


def features(pkg: dict) -> dict[str, list[float]]:
    """One row of numbers per suspect, in the order of NAMES. A settled repair names every change it needs, because one replay proved them together."""
    suspects, root, band = pkg.get("suspects") or {}, pkg.get("root"), pkg.get("band")
    missing, causes, rows = log1p(len(pkg.get("missing_evidence") or [])), pkg.get("causes") or [], {}
    for sid, s in suspects.items():
        outcome = {t: r[0] for t, r in (s.get("tests") or {}).items()}
        others = [o.get("verdict") for k, o in suspects.items() if k != sid]
        as_well = sid != root and sid in causes and band != "LOW"
        named, alive = float(sid == root or as_well), log1p(sum(v in _ALIVE for v in others))
        rows[sid] = [1.0, *(float(s.get("verdict") == v) for v in _VERDICTS), *(float(outcome.get(t) == "SUPPORTS") for t in _SUPPORTING),
                     float(outcome.get("T3") == "NOT_TESTABLE"), float(outcome.get("T5") == "NOT_TESTABLE"), float(sid.startswith("job:")),
                     float(sid.split(":")[0] in ("api", "service", "access")), named, named * (band == "MEDIUM"), named * (band == "HIGH"), named * alive,
                     float("CONFIRMED" in others), alive, missing, float(as_well)]
    return rows


@lru_cache(maxsize=1)
def _model() -> dict:
    return json.loads(FILE.read_text(encoding="utf-8"))


def chance(row: list[float], weights: list[float]) -> float:
    z = sum(w * x for w, x in zip(weights, row))
    return 1 / (1 + exp(-max(-30.0, min(30.0, z))))


def weigh(pkg: dict) -> dict:
    """The fields that go into the package: each suspect's chance, the answer's own chance, and the list to look at."""
    model = _model()
    if pkg["verdict"] == "FALSE_ALARM":
        return dict(calibrated_p=model["false_alarm_right"] if pkg["reference"]["kind"].startswith("independent") else None, suspect_set=None)
    chances = {sid: round(chance(row, model["weights"]), 3) for sid, row in features(pkg).items()}
    for sid, p in chances.items():
        pkg["suspects"][sid]["p"] = p
    names = sorted((sid for sid, p in chances.items() if p >= model["threshold"] or sid == pkg["root"]), key=lambda sid: -chances[sid])
    unsettled = pkg["band"] == "LOW" and names
    return dict(calibrated_p=chances.get(pkg["root"]), suspect_set=dict(names=names, holds_the_cause=model["coverage"], measured_on=model["measured_on"]) if unsettled else None)
