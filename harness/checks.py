from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from schemas.evidence import EvidenceRecord, HypothesisRecord, HypothesisStatus


def _parse_ts(val: Any) -> datetime | None:
    if isinstance(val, datetime):
        return val
    if isinstance(val, str):
        try:
            return datetime.fromisoformat(val.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def _is_relevant_commit(
    diff: dict[str, Any],
    alert_ts: datetime,
    involved_components: set[str],
) -> bool:
    comp = diff.get("component") or diff.get("repo")
    if comp and involved_components and comp not in involved_components and diff.get("component") is not None:
        return False
    ts = _parse_ts(diff.get("timestamp"))
    if ts is not None:
        if ts > alert_ts or (alert_ts - ts) > timedelta(days=7):
            return False
    return True


def evaluate_hypotheses(
    hypotheses: list[HypothesisRecord],
    evidence_store: dict[str, EvidenceRecord],
    alert_ts: datetime,
    involved_components: set[str],
) -> list[HypothesisRecord]:
    """Evaluate each hypothesis against actual evidence content; return INCONCLUSIVE if nothing matches."""
    if not evidence_store:
        for h in hypotheses:
            h.status = HypothesisStatus.INCONCLUSIVE
            h.notes = "No evidence collected."
        return hypotheses

    all_evs = list(evidence_store.values())
    lineage_evs = [e for e in all_evs if e.tool_name == "get_lineage"]
    log_evs = [e for e in all_evs if e.tool_name == "get_logs"]
    metric_evs = [e for e in all_evs if e.tool_name == "get_metrics"]
    git_evs = [e for e in all_evs if e.tool_name == "fetch_git_diffs"]
    config_evs = [e for e in all_evs if e.tool_name == "read_config"]

    log_text = " ".join(
        str(entry.get("msg", ""))
        for e in log_evs
        for entry in e.payload.get("entries", [])
        if isinstance(entry, dict)
    ).lower()

    for h in hypotheses:
        stmt = h.statement.lower()
        h.supporting_evidence_ids = []
        h.refuting_evidence_ids = []

        if "upstream" in stmt or "schema" in stmt:
            edn = next((e.payload.get("earliest_divergent_node") for e in lineage_evs if e.payload.get("earliest_divergent_node")), None)
            if edn:
                h.status = HypothesisStatus.CONFIRMED
                h.supporting_evidence_ids = [e.evidence_id for e in lineage_evs if e.payload.get("earliest_divergent_node")]
                continue

        if "commit" in stmt or "diff" in stmt or "bug" in stmt:
            matched_ids: list[str] = []
            for e in git_evs:
                for d in e.payload.get("diffs", []):
                    if not isinstance(d, dict) or not _is_relevant_commit(d, alert_ts, involved_components):
                        continue
                    changed_files = d.get("files", [])
                    if changed_files and log_text:
                        if any(str(f).lower() in log_text for f in changed_files):
                            matched_ids.append(e.evidence_id)
                    elif "schema" in str(d.get("msg", "")).lower() or "tier" in str(d.get("msg", "")).lower():
                        matched_ids.append(e.evidence_id)
            if matched_ids:
                h.status = HypothesisStatus.CONFIRMED
                h.supporting_evidence_ids = matched_ids
                continue

        if "quota" in stmt or "slot" in stmt or "oom" in stmt or "resource" in stmt:
            saturated = False
            sat_ids: list[str] = []
            for e in metric_evs:
                m = e.payload.get("metrics", {})
                if isinstance(m, dict):
                    util = m.get("slot_utilization") or m.get("quota_utilization") or 0
                    if isinstance(util, (int, float)) and util >= 0.90:
                        saturated = True
                        sat_ids.append(e.evidence_id)
            if saturated:
                h.status = HypothesisStatus.CONFIRMED
                h.supporting_evidence_ids = sat_ids
                continue
            elif metric_evs:
                h.status = HypothesisStatus.REFUTED
                h.refuting_evidence_ids = [e.evidence_id for e in metric_evs]
                continue

        if "key" in stmt or "secret" in stmt or "auth" in stmt:
            if "<REDACTED_KEY_1>" in log_text or "401" in log_text or "unauthorized" in log_text:
                h.status = HypothesisStatus.CONFIRMED
                h.supporting_evidence_ids = [e.evidence_id for e in log_evs + config_evs]
                continue

        h.status = HypothesisStatus.INCONCLUSIVE
        h.notes = "Insufficient confirming or refuting evidence."

    return hypotheses
