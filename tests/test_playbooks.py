from pathlib import Path
import yaml

from schemas.playbook_schema import Playbook


def test_all_playbooks_validate_against_schema():
    pb_dir = Path("playbooks")
    files = sorted(pb_dir.glob("*.yaml"))
    assert len(files) == 10  # 01..09 + fallback.yaml (10_silent_data_corruption removed: the Court tests silent errors in every class)
    for f in files:
        data = yaml.safe_load(f.read_text(encoding="utf-8"))
        pb = Playbook.model_validate(data)
        if f.name == "fallback.yaml":
            assert pb.is_fallback is True
            assert pb.min_independent_sources == 3
            assert pb.confidence_cap == 0.40
