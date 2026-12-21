from __future__ import annotations

import hashlib
import json
from typing import Any


class StagnationError(RuntimeError):
    """Raised when the agent stagnates with no new evidence or state transitions."""


class CycleDetector:
    """Blocks duplicate (tool_name, args_hash) calls and halts stagnation."""

    def __init__(self, duplicate_limit: int = 2, stagnation_limit: int = 2) -> None:
        self.duplicate_limit = duplicate_limit
        self.stagnation_limit = stagnation_limit
        self._call_counts: dict[tuple[str, str], int] = {}
        self._stagnation_steps = 0

    @staticmethod
    def hash_args(kwargs: dict[str, Any]) -> str:
        canonical = json.dumps(kwargs, sort_keys=True, default=str)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]

    def check_and_record(self, tool_name: str, kwargs: dict[str, Any]) -> tuple[bool, str]:
        args_hash = self.hash_args(kwargs)
        key = (tool_name, args_hash)
        count = self._call_counts.get(key, 0) + 1
        self._call_counts[key] = count
        if count > self.duplicate_limit:
            return False, args_hash
        return True, args_hash

    def record_step_progress(self, new_evidence_count: int, state_changed: bool) -> None:
        if new_evidence_count == 0 and not state_changed:
            self._stagnation_steps += 1
        else:
            self._stagnation_steps = 0

        if self._stagnation_steps >= self.stagnation_limit:
            raise StagnationError(
                f"Halted due to stagnation: {self._stagnation_steps} consecutive steps with no new evidence or state transition."
            )
