from __future__ import annotations

from typing import Any


def resolve_dot_path(payload: Any, path: str) -> tuple[bool, Any]:
    """Resolve a dot-separated path (supporting list indices) inside an evidence payload."""
    curr = payload
    for part in path.split("."):
        if isinstance(curr, dict) and part in curr:
            curr = curr[part]
        elif isinstance(curr, list) and part.isdigit() and int(part) < len(curr):
            curr = curr[int(part)]
        else:
            return False, None
    return True, curr


def compute_relation(subject_val: Any, object_val: Any, declared_relation: str) -> str:
    """Deterministically compute ordering/delta relation when both values are comparable."""
    if isinstance(subject_val, (int, float)) and isinstance(object_val, (int, float)):
        if subject_val > object_val:
            return f"increased_vs ({subject_val} > {object_val})"
        if subject_val < object_val:
            return f"decreased_vs ({subject_val} < {object_val})"
        return f"equal_to ({subject_val} == {object_val})"
    return declared_relation
