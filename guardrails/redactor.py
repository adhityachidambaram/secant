"""One redactor for the whole agent. Within an incident the same secret always becomes the same numbered placeholder,
so an engineer can see that two logs used one key without seeing the key."""
from __future__ import annotations

import re
from functools import lru_cache, partial
from pathlib import Path
from typing import Any

import yaml

PATTERNS = Path(__file__).resolve().parent.parent / "config" / "redaction_patterns.yaml"
PLACEHOLDER = re.compile(r"<REDACTED_[A-Z_]+_\d+>")
_SECRET_FIELD = re.compile(r"(?i)(?:password|passwd|pwd|passphrase|passcode|authorization|cookie|session[_-]?id|secret|token|api[_-]?key|access[_-]?key|private[_-]?key|credential)s?$")


@lru_cache(maxsize=4)
def _rules(path: str) -> tuple[list[tuple[str, re.Pattern[str], int]], tuple[str, ...], re.Pattern[str] | None]:
    """The patterns, and two cheap tests that both fail only when no pattern can match. A pattern that gives neither
    a hint nor a shape switches them off, so a new pattern can never be skipped by accident."""
    entries = (yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}).get("patterns", [])
    rules = [(e["placeholder_prefix"], re.compile(e["regex"]), int(e.get("group", 1))) for e in entries]
    if not all(e.get("hint") or e.get("shape") for e in entries):
        return rules, (), None
    hints = tuple(dict.fromkeys(h.lower() for e in entries for h in e.get("hint") or []))
    return rules, hints, re.compile("|".join(e["shape"] for e in entries if e.get("shape")) or "(?!)")


class SemanticRedactor:
    """Correlation-preserving redactor for secrets and personal data."""

    def __init__(self, patterns_path: str | Path = PATTERNS) -> None:
        self._rules, self._hints, self._shape = _rules(str(patterns_path))
        self._value_map: dict[str, str] = {}
        self._counters: dict[str, int] = {}
        self.replacements = 0

    def _get_placeholder(self, prefix: str, secret_value: str) -> str:
        self.replacements += 1
        if secret_value not in self._value_map:
            self._counters[prefix] = self._counters.get(prefix, 0) + 1
            self._value_map[secret_value] = f"<{prefix}_{self._counters[prefix]}>"
        return self._value_map[secret_value]

    def _swap(self, prefix: str, group: int, match: re.Match[str]) -> str:
        secret, full = match.group(group), match.group(0)
        if PLACEHOLDER.fullmatch(secret):
            return full
        start, end = (i - match.start() for i in match.span(group))
        return full[:start] + self._get_placeholder(prefix, secret) + full[end:]

    def _may_match(self, text: str) -> bool:
        if self._shape is None or self._shape.search(text):
            return True
        low = text.lower()
        for hint in self._hints:
            if hint in low:
                return True
        return False

    def redact_text(self, text: str) -> str:
        if not self._may_match(text):
            return text
        for prefix, pattern, group in self._rules:
            text = pattern.sub(partial(self._swap, prefix, group), text)
        return text

    def redact_payload(self, obj: Any) -> Any:
        if isinstance(obj, str):
            return self.redact_text(obj)
        if isinstance(obj, (list, tuple)):
            return [self.redact_payload(item) for item in obj]
        if isinstance(obj, dict):
            return {k: self._redact_field(k, v) for k, v in obj.items()}
        return obj

    def _redact_field(self, key: Any, value: Any) -> Any:
        """A value under a secret-named field is a secret whatever it looks like."""
        if not _SECRET_FIELD.search(str(key)):
            return self.redact_payload(value)
        return self._sensitive(value)

    def _sensitive(self, value: Any) -> Any:
        if isinstance(value, dict):
            return {k: self._sensitive(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [self._sensitive(v) for v in value]
        if value is None or isinstance(value, bool) or value == "":
            return value
        text = str(value)
        if PLACEHOLDER.fullmatch(text):
            return text
        masked = self.redact_text(text)
        if PLACEHOLDER.fullmatch(masked):
            return masked
        return self._get_placeholder("REDACTED_SECRET", text)

    def summary(self) -> dict[str, int]:
        return dict(self._counters)
