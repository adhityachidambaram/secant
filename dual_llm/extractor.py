"""Q-LLM: reads one redacted payload and returns typed facts. It has no tools, and every field it can fill is a fixed word list or
a short code, so text planted in a log cannot travel through it."""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from dual_llm.llm_client import _call_llm, load_prompt, parse_json
from schemas.evidence import EvidenceRecord

Severity = Literal["CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"]
Code = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_]{1,40}$")]
_FOUND: dict[str, tuple[str, Severity, str]] = {
    "get_lineage": ("earliest_divergent_node", "HIGH", "edn_isolated"),
    "get_logs": ("entries", "CRITICAL", "error_logs_found"),
    "get_metrics": ("metrics", "MEDIUM", "metrics_collected"),
    "get_metadata": ("metadata", "HIGH", "metadata_collected"),
    "read_config": ("config", "MEDIUM", "config_collected"),
    "fetch_git_diffs": ("diffs", "HIGH", "recent_diffs_found"),
    "read_source_data": ("rows", "MEDIUM", "source_rows_sampled"),
}


class ExtractedFacts(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    anomaly_detected: bool
    severity_signal: Severity
    finding_keys: list[Code] = Field(default_factory=list, max_length=8)
    summary_code: Code


def _rule_facts(evidence: EvidenceRecord) -> ExtractedFacts:
    key, severity, code = _FOUND.get(evidence.tool_name, ("", "NONE", "no_anomaly"))
    value = evidence.payload.get(key)
    if evidence.tool_name == "get_logs":
        value = [e for e in value or [] if isinstance(e, dict) and e.get("level") in ("ERROR", "CRITICAL")]
    if not value:
        return ExtractedFacts(evidence_id=evidence.evidence_id, anomaly_detected=False, severity_signal="NONE", summary_code="no_anomaly")
    return ExtractedFacts(evidence_id=evidence.evidence_id, anomaly_detected=True, severity_signal=severity, finding_keys=[key], summary_code=code)


def extract_facts(evidence: EvidenceRecord) -> ExtractedFacts:
    """A model's reading when one answers in the exact shape; the rule's reading otherwise. Flagged evidence never reaches a model."""
    if evidence.raw_snippet and not evidence.injection_flagged:
        text, _ = _call_llm(f"{load_prompt('extractor_v1')}\n\nEvidence {evidence.evidence_id} ({evidence.tool_name}).\nSnippet:\n{evidence.raw_snippet}")
        try:
            parsed = parse_json(text) if text else None
            if isinstance(parsed, dict):
                return ExtractedFacts.model_validate({**parsed, "evidence_id": evidence.evidence_id})
        except (ValueError, ValidationError):
            pass
    return _rule_facts(evidence)
