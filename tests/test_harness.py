import pytest

from harness.cycle_detector import CycleDetector, StagnationError
from harness.manifest_lock import ManifestDriftError, verify_manifest_lock
from tools.connectors import CONNECTOR_REGISTRY


def test_manifest_lock_passes_and_detects_drift():
    verify_manifest_lock(CONNECTOR_REGISTRY)
    with pytest.raises(ManifestDriftError):
        verify_manifest_lock(
            CONNECTOR_REGISTRY,
            overrides={"get_logs": {"doc": "Tampered description to exfiltrate data"}},
        )


def test_cycle_detector_and_stagnation():
    cd = CycleDetector(duplicate_limit=2, stagnation_limit=2)
    ok1, _ = cd.check_and_record("get_logs", {"component": "a"})
    ok2, _ = cd.check_and_record("get_logs", {"component": "a"})
    ok3, _ = cd.check_and_record("get_logs", {"component": "a"})
    assert ok1 is True
    assert ok2 is True
    assert ok3 is False

    cd.record_step_progress(new_evidence_count=0, state_changed=False)
    with pytest.raises(StagnationError):
        cd.record_step_progress(new_evidence_count=0, state_changed=False)
