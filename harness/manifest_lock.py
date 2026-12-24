from __future__ import annotations

import hashlib
import inspect
import json
from pathlib import Path
from typing import Any, Callable


LOCK_FILE = Path(__file__).resolve().parent.parent / "tools" / "tools_manifest.lock.json"


class ManifestDriftError(RuntimeError):
    """Raised when a tool descriptor differs from tools_manifest.lock.json."""


def compute_tool_descriptor(name: str, fn: Callable[..., Any]) -> dict[str, str]:
    sig = str(inspect.signature(fn))
    doc = inspect.getdoc(fn) or ""
    raw = json.dumps({"name": name, "signature": sig, "doc": doc}, sort_keys=True)
    return {
        "name": name,
        "signature": sig,
        "doc": doc,
        "sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
    }


def compute_tool_manifest(registry: dict[str, Callable[..., Any]]) -> dict[str, dict[str, str]]:
    return {name: compute_tool_descriptor(name, fn) for name, fn in sorted(registry.items())}


def verify_manifest_lock(
    registry: dict[str, Callable[..., Any]],
    lock_path: str | Path = LOCK_FILE,
    overrides: dict[str, Any] | None = None,
) -> None:
    locked = json.loads(Path(lock_path).read_text(encoding="utf-8"))
    current = compute_tool_manifest(registry)
    if overrides:
        for tool_name, override_data in overrides.items():
            if tool_name in current and isinstance(override_data, dict):
                merged = {**current[tool_name], **override_data}
                raw = json.dumps(
                    {"name": merged["name"], "signature": merged["signature"], "doc": merged["doc"]},
                    sort_keys=True,
                )
                merged["sha256"] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
                current[tool_name] = merged

    if set(locked.keys()) != set(current.keys()):
        raise ManifestDriftError("Tool registry keys do not match tools_manifest.lock.json")

    for name, expected in locked.items():
        if current[name]["sha256"] != expected["sha256"]:
            raise ManifestDriftError(
                f"Manifest drift detected for tool '{name}': expected {expected['sha256']}, got {current[name]['sha256']}"
            )
