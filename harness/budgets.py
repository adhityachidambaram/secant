from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml


@lru_cache(maxsize=1)
def load_budgets() -> dict[str, Any]:
    """Time, token, loop and confidence limits from config/budgets.yaml, the only place they are set."""
    path = Path(__file__).resolve().parent.parent / "config" / "budgets.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def scope_level() -> int:
    """1: diagnose only, the remedy stays null. 2: also prepare a remedy for a person to approve. SECANT_LEVEL overrides the file."""
    asked = str(os.environ.get("SECANT_LEVEL") or load_budgets().get("level", 1)).strip()
    if asked not in ("1", "2"):
        raise ValueError(f"SECANT_LEVEL is 1 or 2, not {asked!r}")
    return int(asked)
