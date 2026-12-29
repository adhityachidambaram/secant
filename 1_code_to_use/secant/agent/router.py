from __future__ import annotations

from pathlib import Path

import yaml

from schemas.playbook_schema import Playbook


PLAYBOOKS_DIR = Path(__file__).resolve().parent.parent / "playbooks"
FALLBACK = "fallback"


def load_playbook(failure_class: str, playbooks_dir: str | Path = PLAYBOOKS_DIR) -> Playbook:
    pb_dir = Path(playbooks_dir)
    candidate = pb_dir / f"{failure_class}.yaml"
    if not candidate.exists():
        candidate = pb_dir / f"{FALLBACK}.yaml"
    data = yaml.safe_load(candidate.read_text(encoding="utf-8"))
    return Playbook.model_validate(data)
