from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from guardrails.injection_guard import scan_for_injection
from guardrails.redactor import SemanticRedactor
from schemas.evidence import EvidenceRecord, TaintLevel, ToolFailure
from schemas.incident_bundle import IncidentBundle
from tools.connectors import CONNECTOR_REGISTRY

ALLOWED_VERBS = ("get", "list", "fetch", "read", "search")


class ReadOnlyViolationError(PermissionError):
    """Raised when a non-read-only tool verb is requested."""


class ReadOnlyToolProxy:
    """Enforces read-only allowlist, redaction, injection scanning, and failure isolation."""

    def __init__(self, bundle: IncidentBundle, redactor: SemanticRedactor) -> None:
        self.bundle = bundle
        self.redactor = redactor
        self._ev_counter = 0

    @staticmethod
    def is_allowed_verb(tool_name: str) -> bool:
        verb = tool_name.split("_", 1)[0].lower()
        return verb in ALLOWED_VERBS

    def invoke(self, tool_name: str, **kwargs: Any) -> EvidenceRecord | ToolFailure:
        if not self.is_allowed_verb(tool_name):
            raise ReadOnlyViolationError(
                f"Blocked non-read-only tool '{tool_name}'. Allowed verbs: {ALLOWED_VERBS}"
            )

        now = datetime.now(timezone.utc)
        if tool_name in self.bundle.simulated_failures:
            return ToolFailure(
                source=tool_name,
                tool_name=tool_name,
                reason=self.bundle.simulated_failures[tool_name],
                occurred_at=now,
            )

        fn = CONNECTOR_REGISTRY.get(tool_name)
        if fn is None:
            return ToolFailure(
                source=tool_name,
                tool_name=tool_name,
                reason=f"Unknown tool '{tool_name}'",
                occurred_at=now,
            )

        before = self.redactor.replacements
        try:
            raw_payload = fn(self.bundle, **kwargs)
        except (AttributeError, KeyError, TypeError, ValueError) as exc:  # odd data in one source is a failed tool, not a failed run
            return ToolFailure(source=tool_name, tool_name=tool_name, reason=f"could not read this source: {type(exc).__name__}", occurred_at=now)
        flagged, notes = scan_for_injection(json.dumps(raw_payload, sort_keys=True, default=str, ensure_ascii=False))
        redacted_payload = self.redactor.redact_payload(raw_payload)
        redacted_text = json.dumps(redacted_payload, sort_keys=True, default=str, ensure_ascii=False)

        self._ev_counter += 1
        ev_id = f"ev-{self._ev_counter:03d}"
        sha = hashlib.sha256(redacted_text.encode("utf-8")).hexdigest()

        taint = (
            TaintLevel.TRUSTED_METADATA
            if tool_name == "get_lineage"
            else TaintLevel.UNTRUSTED_EXTERNAL
        )

        return EvidenceRecord(
            evidence_id=ev_id,
            source=tool_name,
            tool_name=tool_name,
            collected_at=now,
            taint=taint,
            redacted=self.redactor.replacements > before,
            injection_flagged=flagged,
            injection_notes=notes,
            payload=redacted_payload,
            raw_snippet=redacted_text[:500],
            sha256=sha,
        )
