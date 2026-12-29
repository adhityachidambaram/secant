from pathlib import Path
import json
import shutil

from secant_court.verify import verify
from ingest.anything.lines import report_events
from ingest.anything.wide import samples


def test_report_tags_are_events_not_confirmed_causes():
    events, releases = report_events("Report 2026-05-01 UTC\n10:30Z OPS-54: changed settings", ("note",))
    assert events[0].ts == "2026-05-01T10:30:00" and not releases


def test_mixed_readings():
    rows = [{"time": f"2026-05-01T00:0{i}Z", "api_latency_ms": i, "retry_limit": 4} for i in range(2)]
    assert len(samples(rows)) == 4
    assert not samples([dict(r, customer_id=1) for r in rows])


def test_reference_checks(tmp_path):
    root = Path(__file__).resolve().parents[1] / "level2/paired/wrong_unit+legit_edit"
    pkg = json.loads((root / "report/approval_package.json").read_text())
    checks = pkg["court"]["verification"]
    after = root / "after"
    assert verify(after, checks, reference=after)["status"] == "CANNOT_TELL"
    assert verify(after, checks, reference=root / "before")["status"] == "NOT_FIXED"
    # Synthetic copy tests comparator equality only. Never used as recovery evidence.
    ref = tmp_path / "reference"
    shutil.copytree(after, ref)
    assert verify(after, checks, reference=ref)["status"] == "FIXED"
    (ref / "snapshot.duckdb").unlink()
    assert verify(after, checks, reference=ref)["status"] == "CANNOT_TELL"
