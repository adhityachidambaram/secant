"""Hypothesis checks: evidence only.

Each playbook hypothesis may name one check from CHECKS (playbook field `hypothesis_checks`, same order as
`initial_hypotheses`). A check reads the evidence store and returns CONFIRMED, REFUTED or nothing.
A hypothesis with no check stays INCONCLUSIVE and the Court's tests decide.

Removed Dec 23 (red item R2): verdicts chosen by words in the hypothesis text ('upstream', 'schema', 'commit',
'quota', 'key'), the commit-message 'tier' shortcut and the placeholder-token match. They confirmed wrong causes
whenever the wording happened to match.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any, Callable

from schemas.evidence import EvidenceRecord, HypothesisRecord, HypothesisStatus

Result = tuple[HypothesisStatus, list[str], list[str]] | None


def _parse_ts(val: Any) -> datetime | None:
    if isinstance(val, datetime):
        return val
    if isinstance(val, str):
        try:
            return datetime.fromisoformat(val.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def _is_relevant_commit(diff: dict[str, Any], alert_ts: datetime, involved_components: set[str]) -> bool:
    comp = diff.get("component") or diff.get("repo")
    if comp and involved_components and comp not in involved_components and diff.get("component") is not None:
        return False
    ts = _parse_ts(diff.get("timestamp"))
    if ts is not None and (ts > alert_ts or (alert_ts - ts) > timedelta(days=7)):
        return False
    return True


def _by_tool(store: dict[str, EvidenceRecord], tool: str) -> list[EvidenceRecord]:
    return [e for e in store.values() if e.tool_name == tool]


def _log_lines(store: dict[str, EvidenceRecord]) -> list[tuple[str, str]]:
    return [(e.evidence_id, str(entry.get("msg", "")))
            for e in _by_tool(store, "get_logs") for entry in e.payload.get("entries", []) if isinstance(entry, dict)]


def lineage_edn_on_path(store, alert_ts, involved) -> Result:
    hits = [e.evidence_id for e in _by_tool(store, "get_lineage")
            if e.payload.get("earliest_divergent_node") and (not involved or e.payload["earliest_divergent_node"] in involved)]
    return (HypothesisStatus.CONFIRMED, hits, []) if hits else None


def schema_fingerprint_changed(store, alert_ts, involved) -> Result:
    lin = _by_tool(store, "get_lineage")
    flags = {e.evidence_id: [n.get("schema_changed") for n in e.payload.get("nodes", []) if isinstance(n, dict)] for e in lin}
    changed = [eid for eid, seen in flags.items() if any(seen)]
    compared = [eid for eid, seen in flags.items() if any(s is not None for s in seen)]
    if changed and lineage_edn_on_path(store, alert_ts, involved):
        return HypothesisStatus.CONFIRMED, changed, []
    if compared and not changed:
        return HypothesisStatus.REFUTED, [], compared
    return None


def commit_touches_logged_file(store, alert_ts, involved) -> Result:
    logs = " ".join(m for _, m in _log_lines(store)).lower()
    hits = []
    for e in _by_tool(store, "fetch_git_diffs"):
        for d in e.payload.get("diffs", []):
            if isinstance(d, dict) and _is_relevant_commit(d, alert_ts, involved):
                if any(str(f).lower() in logs for f in d.get("files", []) if f):
                    hits.append(e.evidence_id)
    return (HypothesisStatus.CONFIRMED, sorted(set(hits)), []) if hits else None


def _saturated(keys: tuple[str, ...]) -> Callable:
    def check(store, alert_ts, involved) -> Result:
        present, sat = [], []
        for e in _by_tool(store, "get_metrics"):
            m = e.payload.get("metrics", {})
            vals = [m.get(k) for k in keys if isinstance(m, dict) and isinstance(m.get(k), (int, float))]
            if vals:
                present.append(e.evidence_id)
                if max(vals) >= 0.90:
                    sat.append(e.evidence_id)
        if sat:
            return HypothesisStatus.CONFIRMED, sat, []
        if present:
            return HypothesisStatus.REFUTED, [], present
        return None
    return check


def _logged(pattern: str) -> Callable:
    rx = re.compile(pattern, re.I)

    def check(store, alert_ts, involved) -> Result:
        hits = sorted({eid for eid, msg in _log_lines(store) if rx.search(msg)})
        return (HypothesisStatus.CONFIRMED, hits, []) if hits else None
    return check


CHECKS: dict[str, Callable[..., Result]] = {
    "lineage_edn_on_path": lineage_edn_on_path,
    "schema_fingerprint_changed": schema_fingerprint_changed,
    "commit_touches_logged_file": commit_touches_logged_file,
    "memory_saturated": _saturated(("memory_utilization",)),
    "slot_or_quota_saturated": _saturated(("slot_utilization", "quota_utilization")),
    "credential_error_logged": _logged(r"\b401\b|unauthori[sz]ed|unauthenticated|(invalid|expired|mismatched) (api )?(key|token|credential)|(key|token|credential)s? (mismatch|expired|invalid)"),
    "permission_error_logged": _logged(r"\b403\b|permission denied|forbidden|access denied"),
    "rate_limit_logged": _logged(r"\b429\b|rate.?limit|too many requests|quota exceeded"),
}


def evaluate_hypotheses(
    hypotheses: list[HypothesisRecord],
    evidence_store: dict[str, EvidenceRecord],
    alert_ts: datetime,
    involved_components: set[str],
) -> list[HypothesisRecord]:
    for h in hypotheses:
        h.supporting_evidence_ids, h.refuting_evidence_ids = [], []
        fn = CHECKS.get(h.check or "")
        res = fn(evidence_store, alert_ts, involved_components) if (fn and evidence_store) else None
        if res is None:
            h.status = HypothesisStatus.INCONCLUSIVE
            h.notes = "No check result; the Court's tests decide." if h.check else "No evidence check for this hypothesis; the Court's tests decide."
            continue
        h.status, h.supporting_evidence_ids, h.refuting_evidence_ids = res
        h.notes = f"check {h.check}"
    return hypotheses
