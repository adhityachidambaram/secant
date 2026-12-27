"""Phase 3: finding when a service system went wrong, from its readings alone, for a bundle without an alert."""
import json
import sys
from pathlib import Path

import numpy as np

from secant_court import detect

ROOT = Path(__file__).resolve().parents[1]
SYSTEMS = ROOT / "SECANT_RESEARCH/reconstructed_incidents/systems"


def _readings(jump_at: int | None, size: float = 3.0, n: int = 40) -> tuple[list[float], list[str], np.ndarray]:
    rng = np.random.default_rng(1)
    x = np.column_stack([0.2 + 0.01 * rng.standard_normal(n), 0.010 + 0.0005 * rng.standard_normal(n), 25e6 + 1e4 * rng.standard_normal(n)])
    if jump_at is not None:
        x[jump_at:, 1] *= size
    return [1_798_300_000.0 + i for i in range(n)], ["shop_cpu", "stock_latency-90", "shop_mem"], x


def test_a_reading_that_leaves_its_range_names_its_service_and_the_moment():
    times, columns, x = _readings(25, size=50.0)  # answers fifty times slower: healthy systems' latency alone moves a few hundred spreads
    found = detect.first_alarm(times, columns, x)
    assert found is not None and (found.node, found.measure) == ("stock", "latency-90") and found.at == times[26]


def test_readings_that_stay_as_usual_raise_no_alarm():
    assert detect.first_alarm(*_readings(None)) is None


def test_a_reading_that_never_moved_before_is_not_judged_by_a_spread_of_nothing():
    times, columns, x = _readings(None)
    x[:, 0] = 0.0
    x[30, 0] = 0.01  # one tiny tick on a reading that was always zero
    assert detect.first_alarm(times, columns, x) is None


def test_too_few_readings_say_nothing():
    times, columns, x = _readings(5, n=12)
    assert detect.first_alarm(times, columns, x) is None


def test_the_limits_were_learned_from_learning_recordings_only():
    stored = json.loads(detect.FILE.read_text(encoding="utf-8"))
    assert "seeds below 2000" in stored["learned_from"] and set(stored["limits"]) >= {"robust cpu", "robust mem", "robust error", "robust latency-90"}


def test_a_bundle_without_an_alert_gets_its_moment_from_the_readings(tmp_path):
    sys.path.insert(0, str(ROOT / "SECANT_RESEARCH/ingestion"))
    import formats
    from ingest.anything.assemble import read_any
    folder = next(f for f in sorted(SYSTEMS.iterdir()) if f.name.endswith("_refuses"))
    made = formats.write_all(folder, tmp_path / "made")["zipkin"]
    (made / "alertmanager.json").unlink()
    out = read_any(made, tmp_path / "evidence")
    alert = json.loads((out / "alert.json").read_text(encoding="utf-8"))
    truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
    from ingest.anything.times import moment
    assert alert["kind"] == "service" and moment(truth["fault_on"]) <= alert["started_at"] <= moment(truth["fault_on"] + 6)
