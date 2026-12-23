from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


InterventionType = str  # names come from the metric contract (p2/contracts/*.yaml)
_OLD_INTERVENTIONS = Literal[
    "use_reference_fx",
    "keep_unmatched_orders",
    "previous_query_version",
]

P2Outcome = Literal[
    "VERIFIED",
    "PARTIAL",
    "INCONCLUSIVE",
    "NO_CORRUPTION_FOUND",
]


class MetricContract(BaseModel):
    model_config = ConfigDict(extra="forbid")

    metric_name: str = "daily_revenue"
    day: str
    tolerance: int = 0
    allowed_interventions: list[InterventionType] = Field(
        default_factory=lambda: [
            "use_reference_fx",
            "keep_unmatched_orders",
            "previous_query_version",
        ]
    )


class ReconciliationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_total: int
    observed_total: int
    gap: int
    unmatched_payments_total: int = 0
    is_within_tolerance: bool


class CounterfactualResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    interventions: tuple[InterventionType, ...]
    replayed_total: int
    recovered_amount: int
    remaining_gap: int
    fidelity_passed: bool


class ShapleyShare(BaseModel):
    model_config = ConfigDict(extra="forbid")

    intervention: InterventionType
    share_amount: float
    status: Literal["CONFIRMED", "REFUTED", "INCONCLUSIVE"]


class AttributionReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    snapshot_hash: str
    reconciliation: ReconciliationResult
    fidelity_passed: bool
    baseline_replayed_total: int
    replays: list[CounterfactualResult]
    shares: list[ShapleyShare]
    residual: float
    explained_fraction: float
    outcome: P2Outcome
    advisory_notes: list[str] = Field(default_factory=list)
