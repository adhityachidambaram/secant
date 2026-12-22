from __future__ import annotations

import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from dual_llm.llm_client import _call_llm
from schemas.evidence import EvidenceRecord


class ExtractedFacts(BaseModel):
    """Q-LLM strict schema output: zero tool permissions, reads one redacted payload."""

    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    anomaly_detected: bool
    severity_signal: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"]
    finding_keys: list[str] = Field(default_factory=list)
    summary_code: str


def extract_facts(evidence: EvidenceRecord) -> ExtractedFacts:
    """Q-LLM: extracts typed facts from a single secret-redacted EvidenceRecord."""
    payload = evidence.payload
    anomaly = False
    severity: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"] = "NONE"
    keys: list[str] = []
    code = "no_anomaly"

    if evidence.tool_name == "get_lineage":
        if payload.get("earliest_divergent_node"):
            anomaly = True
            severity = "HIGH"
            keys.append("earliest_divergent_node")
            code = "edn_isolated"
    elif evidence.tool_name == "get_logs":
        entries = payload.get("entries", [])
        if any(e.get("level") in ("ERROR", "CRITICAL") for e in entries if isinstance(e, dict)):
            anomaly = True
            severity = "CRITICAL"
            keys.append("entries")
            code = "error_logs_found"
    elif evidence.tool_name == "get_metrics":
        metrics = payload.get("metrics", {})
        if metrics:
            anomaly = True
            severity = "MEDIUM"
            keys.append("metrics")
            code = "metrics_collected"
    elif evidence.tool_name == "get_metadata":
        meta = payload.get("metadata", {})
        if meta:
            anomaly = True
            severity = "HIGH"
            keys.append("metadata")
            code = "metadata_collected"
    elif evidence.tool_name == "read_config":
        cfg = payload.get("config", {})
        if cfg:
            anomaly = True
            severity = "MEDIUM"
            keys.append("config")
            code = "config_collected"
    elif evidence.tool_name == "fetch_git_diffs":
        diffs = payload.get("diffs", [])
        if diffs:
            anomaly = True
            severity = "HIGH"
            keys.append("diffs")
            code = "recent_diffs_found"
    elif evidence.tool_name == "read_source_data":
        rows = payload.get("rows", [])
        if rows:
            anomaly = True
            severity = "MEDIUM"
            keys.append("rows")
            code = "source_rows_sampled"

    if not evidence.injection_flagged and evidence.raw_snippet:
        prompt = (
            f"Extract facts from redacted evidence {evidence.evidence_id} ({evidence.tool_name}). "
            'Return ONLY JSON matching {"evidence_id": str, "anomaly_detected": bool, '
            '"severity_signal": "CRITICAL"|"HIGH"|"MEDIUM"|"LOW"|"NONE", '
            '"finding_keys": [str], "summary_code": str}.\n'
            f"Snippet:\n{evidence.raw_snippet}"
        )
        text, _ = _call_llm(prompt)
        if text:
            try:
                parsed = json.loads(text.strip().strip("`").removeprefix("json").strip())
                parsed["evidence_id"] = evidence.evidence_id
                return ExtractedFacts.model_validate(parsed)
            except Exception:
                pass

    return ExtractedFacts(
        evidence_id=evidence.evidence_id,
        anomaly_detected=anomaly,
        severity_signal=severity,
        finding_keys=keys,
        summary_code=code,
    )
