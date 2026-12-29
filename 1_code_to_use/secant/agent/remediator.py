from __future__ import annotations

from agent.state import AgentState
from schemas.approval_package import DiagnosisResult, RemediationRecommendation

_REMEDIATION_TEMPLATES: dict[str, dict[str, object]] = {
    "schema_change": {
        "proposed_change": (
            "[PROPOSED — NOT EXECUTED] Align downstream schema/contract with upstream "
            "column definitions and add a pre-ingest schema validation check."
        ),
        "risks": [
            "Downstream consumers may require backfill if historical partitions lack new columns.",
            "Strict contract enforcement will fail fast on future upstream drift.",
        ],
        "validation_plan": [
            "Run schema-diff dry-run against staging tables.",
            "Execute downstream transformation unit tests and verify row counts.",
        ],
        "rollback_plan": "Revert the schema mapping commit and restore the previous view/table DDL.",
    },
    "sql_error": {
        "proposed_change": (
            "[PROPOSED — NOT EXECUTED] Fix the failing SQL/transformation query syntax or "
            "type cast and add a query-lint check in CI."
        ),
        "risks": [
            "Type-cast changes may alter rounding or NULL handling in downstream aggregates.",
        ],
        "validation_plan": [
            "Run EXPLAIN / dry-run on the updated SQL against staging data.",
            "Compare output row counts and checksums against baseline.",
        ],
        "rollback_plan": "Revert the SQL model commit and re-trigger the pipeline from the last good checkpoint.",
    },
    "auth_permission": {
        "proposed_change": (
            "[PROPOSED — NOT EXECUTED] Rotate or renew the expired credential/token and "
            "verify least-privilege IAM role bindings for the affected service."
        ),
        "risks": [
            "Credential rotation may briefly interrupt active jobs using the old secret.",
            "Over-broad IAM grants violate least-privilege policy.",
        ],
        "validation_plan": [
            "Verify read-only connectivity check with the renewed credential in staging.",
            "Confirm zero 401/403 errors in service logs after rotation.",
        ],
        "rollback_plan": "Restore the previous secret version in the secret manager if rotation breaks dependent jobs.",
    },
    "infra_config": {
        "proposed_change": (
            "[PROPOSED — NOT EXECUTED] Revert or correct the misconfigured infrastructure "
            "parameter and pin configuration values in version control."
        ),
        "risks": [
            "Configuration reload may trigger a brief rolling restart of affected workers.",
        ],
        "validation_plan": [
            "Validate configuration syntax and run a dry-run diff.",
            "Monitor resource utilization and error rates for 15 minutes post-apply.",
        ],
        "rollback_plan": "Restore the previous configuration revision and reload the service.",
    },
    "api_rate_limit": {
        "proposed_change": (
            "[PROPOSED — NOT EXECUTED] Add exponential backoff with jitter, respect "
            "Retry-After headers, and reduce concurrent request batch size."
        ),
        "risks": [
            "Increased backoff may extend total pipeline runtime.",
        ],
        "validation_plan": [
            "Replay failed API batch in staging with rate-limit throttling enabled.",
            "Confirm HTTP 429 rate drops to zero.",
        ],
        "rollback_plan": "Revert concurrency and retry configuration to previous defaults.",
    },
    "data_quality": {
        "proposed_change": (
            "[PROPOSED — NOT EXECUTED] Quarantine malformed source records, add null/range "
            "assertions at ingestion, and alert upstream data owners."
        ),
        "risks": [
            "Quarantining records reduces downstream row counts until upstream data is fixed.",
        ],
        "validation_plan": [
            "Run data-quality suite on quarantined vs. clean partitions.",
            "Verify downstream SLAs and null-rate thresholds pass.",
        ],
        "rollback_plan": "Disable the strict quarantine filter and reprocess the raw partition.",
    },
}

_DEFAULT_TEMPLATE: dict[str, object] = {
    "proposed_change": (
        "[PROPOSED — NOT EXECUTED] Apply targeted fix to the affected component "
        "identified in the root-cause diagnosis and add regression monitoring."
    ),
    "risks": [
        "Unverified side effects on downstream consumers if dependencies are not re-tested.",
    ],
    "validation_plan": [
        "Re-run the failing job/check in a staging or dry-run environment.",
        "Verify error signals clear and downstream metrics stabilize.",
    ],
    "rollback_plan": "Revert the proposed change and restore the last known good state.",
}


def build_remediation_recommendation(
    state: AgentState,
    diagnosis: DiagnosisResult,
) -> RemediationRecommendation | None:
    """Build a read-only, unexecuted Level 2 remediation recommendation."""
    if state.observe is None:
        return None
    if state.observe.is_false_alarm or diagnosis.root_cause_summary.lower().startswith(("undetermined", "not settled")):  # report 10: nothing to fix while it is not settled
        return None

    failure_class = state.observe.failure_class
    template = _REMEDIATION_TEMPLATES.get(failure_class, _DEFAULT_TEMPLATE)
    affected = [state.bundle.signal.component]
    blast = ", ".join(affected)

    return RemediationRecommendation(
        target_repo=state.bundle.signal.source_system,
        target_file=affected[0] if affected else None,
        proposed_change=str(template["proposed_change"]),
        risks=list(template["risks"]),  # type: ignore[arg-type]
        blast_radius=f"Affected components: {blast}",
        validation_plan=list(template["validation_plan"]),  # type: ignore[arg-type]
        rollback_plan=str(template["rollback_plan"]),
    )
