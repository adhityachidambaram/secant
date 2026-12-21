from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml


class SemanticRedactor:
    """Correlation-preserving semantic redactor for secrets and PII."""

    def __init__(self, patterns_path: str | Path = "config/redaction_patterns.yaml") -> None:
        raw = yaml.safe_load(Path(patterns_path).read_text(encoding="utf-8"))
        self._rules: list[tuple[str, str, re.Pattern[str], int]] = []
        for entry in raw.get("patterns", []):
            self._rules.append(
                (
                    entry["name"],
                    entry["placeholder_prefix"],
                    re.compile(entry["regex"]),
                    int(entry.get("group", 1)),
                )
            )
        self._value_map: dict[str, str] = {}
        self._counters: dict[str, int] = {}

    def _get_placeholder(self, prefix: str, secret_value: str) -> str:
        if secret_value in self._value_map:
            return self._value_map[secret_value]
        idx = self._counters.get(prefix, 0) + 1
        self._counters[prefix] = idx
        placeholder = f"<{prefix}_{idx}>"
        self._value_map[secret_value] = placeholder
        return placeholder

    def redact_text(self, text: str) -> str:
        result = text
        for _name, prefix, pattern, group_idx in self._rules:
            def _replace(match: re.Match[str]) -> str:
                secret = match.group(group_idx)
                placeholder = self._get_placeholder(prefix, secret)
                full = match.group(0)
                return full.replace(secret, placeholder, 1)

            result = pattern.sub(_replace, result)
        return result

    def redact_payload(self, obj: Any) -> Any:
        if isinstance(obj, str):
            return self.redact_text(obj)
        if isinstance(obj, list):
            return [self.redact_payload(item) for item in obj]
        if isinstance(obj, dict):
            return {k: self.redact_payload(v) for k, v in obj.items()}
        return obj

    def summary(self) -> dict[str, int]:
        return dict(self._counters)
