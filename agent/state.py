from __future__ import annotations

from dataclasses import dataclass, field

from claims.schema import RenderedClaim
from schemas.approval_package import ObserveResult
from schemas.evidence import EvidenceRecord, HypothesisRecord, ToolFailure
from schemas.incident_bundle import IncidentBundle
from schemas.playbook_schema import Playbook
from schemas.reasoning_trace import TraceStep


@dataclass
class AgentState:
    bundle: IncidentBundle
    observe: ObserveResult | None = None
    playbook: Playbook | None = None
    edn_node: str | None = None
    evidence_store: dict[str, EvidenceRecord] = field(default_factory=dict)
    tool_failures: list[ToolFailure] = field(default_factory=list)
    hypotheses: list[HypothesisRecord] = field(default_factory=list)
    verified_claims: list[RenderedClaim] = field(default_factory=list)
    unverified_claims: list[RenderedClaim] = field(default_factory=list)
    steps: list[TraceStep] = field(default_factory=list)
    injection_flags: list[str] = field(default_factory=list)
    loopback_count: int = 0
