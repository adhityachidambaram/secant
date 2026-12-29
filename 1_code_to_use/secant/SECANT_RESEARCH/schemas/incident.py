"""The shape of one incident record. Evidence from the source and our reading of it are kept in separate fields."""
from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

CLASSES = {
    0: ("physical_event", "Power, cooling, cable or hardware loss (outside the nine classes)"), 1: ("pipeline_failure", "A job, sync or stream stops or runs late"), 2: ("schema_or_contract_change", "Fields, types or interfaces change"),
    3: ("sql_or_transformation_defect", "A query or transformation gives wrong results or bad plans"), 4: ("gcp_degradation_or_misconfiguration", "A Google Cloud service is degraded or set up wrongly"), 5: ("auth_permission_connectivity", "Credentials, permissions, certificates or names"),
    6: ("infrastructure_or_configuration_change", "A change to configuration, capacity, network or platform"), 7: ("api_or_dependency_failure", "Another service fails, limits or floods"), 8: ("data_quality_or_source_defect", "The data are wrong, missing or damaged"),
    9: ("framework_or_application_defect", "A fault in code or in a library"),
}
Level = Literal[1, 2, 3, 4, 5, 6]


class Reading(BaseModel):
    """Our words. Never presented as a quotation."""
    model_config = ConfigDict(extra="forbid")
    root_cause: str | None
    trigger: str | None = None
    failure_classes: list[int]
    failure_subtype: str | None
    causal_chain: list[str] = []
    mechanism: str | None = None
    cause_certainty: Literal["stated", "preliminary", "suspected", "partial", "not_stated"]
    read_by_hand: bool


class Incident(BaseModel):
    model_config = ConfigDict(extra="forbid")
    incident_id: str = Field(pattern=r"^INC-[0-9a-f]{12}$")
    source_id: str
    source_url: str = Field(pattern=r"^https?://")
    source_type: Literal["official_postmortem", "official_status_feed", "secondary_report"]
    primary_or_secondary: Literal["primary", "secondary"]
    evidence_level: Level
    title: str
    organisation: str
    service: str | None
    incident_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    publication_date: str | None = None
    failure_class: str
    failure_subtype: str | None
    root_cause: str | None
    trigger: str | None
    symptoms: str | None
    affected_components: list[str]
    upstream_dependencies: list[str]
    downstream_dependencies: list[str]
    timeline: list[dict[str, str]]
    duration_minutes: int | None = Field(default=None, ge=0)
    metrics: None = None
    logs: None = None
    traces: None = None
    configuration_changes: str | None
    deployment_history: str | None
    business_impact: str | None
    remediation: str | None
    validation: str | None
    confidence: Literal["high", "medium", "low"]
    missing_evidence: list[str]
    telemetry_provenance: Literal["none published in usable form"]
    synthetic_status: Literal["historical"]
    reconstruction: str | None
    interpretation: Reading
    source_sha256: str | None

    @model_validator(mode="after")
    def _honest(self) -> Incident:
        if self.evidence_level <= 3 and self.root_cause and not self.interpretation.read_by_hand:
            raise ValueError("a cause may be recorded only after a person or model has read the source")
        if self.evidence_level == 1 and not self.root_cause:
            raise ValueError("level 1 needs an explicit cause")
        if self.failure_class not in {name for name, _ in CLASSES.values()}:
            raise ValueError(f"{self.failure_class} is not a class of the taxonomy")
        if self.incident_date:
            date.fromisoformat(self.incident_date)
        return self
