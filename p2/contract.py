from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

DEFAULT_CONTRACT = Path(__file__).with_name("contracts") / "revenue.yaml"


@lru_cache(maxsize=8)
def load_contract(path: str | Path = DEFAULT_CONTRACT) -> dict:
    """Load a metric contract: the SQL and allowed interventions live in YAML, never in engine code (Rule 3)."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    for key in ("expected_sql", "observed_sql"):
        if not data.get(key):
            raise ValueError(f"metric contract {path} is missing {key}")
    data.setdefault("interventions", {})
    return data


def apply_interventions(sql: str, interventions: tuple[str, ...], contract: dict) -> str:
    """Apply each named intervention's exact text replacements; an unknown name is refused."""
    out = sql
    for name in interventions:
        if name not in contract["interventions"]:
            raise ValueError(f"intervention {name!r} is not allowed by the metric contract")
        for old, new in contract["interventions"][name] or []:
            if old not in out:
                raise ValueError(f"intervention {name!r}: text {old!r} not found in the metric SQL")
            out = out.replace(old, new, 1)
    return out
