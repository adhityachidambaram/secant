from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class AlertSignal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    signal_id: str
    timestamp: datetime
    source_system: str
    component: str
    severity: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]
    title: str
    description: str
    metrics: dict[str, float | int | str] = Field(default_factory=dict)
    related_alerts: list[str] = Field(default_factory=list)


class LineageNode(BaseModel):
    model_config = ConfigDict(extra="forbid")

    node_id: str
    node_type: str
    status: Literal["HEALTHY", "DEGRADED", "FAILED", "UNKNOWN"] = "UNKNOWN"
    freshness_lag_seconds: float | None = None
    schema_fingerprint: str | None = None
    prior_healthy_fingerprint: str | None = None
    metrics: dict[str, float | int | str] = Field(default_factory=dict)


class LineageEdge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    upstream_id: str
    downstream_id: str
    relation: str = "feeds"


class IncidentBundle(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bundle_id: str
    schema_version: str = "1.0"
    signal: AlertSignal
    lineage_nodes: list[LineageNode] = Field(default_factory=list)
    lineage_edges: list[LineageEdge] = Field(default_factory=list)
    fixtures: dict[str, Any] = Field(default_factory=dict)
    simulated_failures: dict[str, str] = Field(default_factory=dict)
    manifest_overrides: dict[str, Any] = Field(default_factory=dict)
    # Independent reference for the reported value (for example the settlement ledger): {"expected": float, "source": str}.
    # Without it, false alarms cannot be closed with confidence and the Court never answers HIGH.
    reference: dict[str, Any] | None = None
    # Optional folder with the Court's full bundle (snapshot.duckdb, runs, changes, metrics, SQL) when the organisers give one.
    court_folder: str | None = None
