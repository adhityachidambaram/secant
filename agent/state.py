from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone

from claims.schema import RenderedClaim
from schemas.approval_package import ObserveResult
from schemas.evidence import EvidenceRecord, HypothesisRecord, ToolFailure
from schemas.incident_bundle import IncidentBundle
from schemas.playbook_schema import Playbook
from schemas.reasoning_trace import TraceStep

Listener = Callable[[dict], None]


@dataclass
class AgentState:
    """Everything one run has learned so far. A listener, if given, hears each step as it happens."""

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
    called: set[tuple[str, str]] = field(default_factory=set)
    loopback_count: int = 0
    listen: Listener | None = None

    def note(self, phase: str, action: str, notes: str = "", evidence_ids: list[str] | None = None, **tool) -> None:
        """Add one step to the reasoning trace."""
        self.steps.append(TraceStep(step_index=len(self.steps) + 1, phase=phase, action=action, notes=notes, evidence_ids=evidence_ids or [],
                                    timestamp=datetime.now(timezone.utc), **tool))
        if self.listen:
            self.listen(dict(stage=phase, action=action))
