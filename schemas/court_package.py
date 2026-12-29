"""The Court's answer as other programs may rely on it. Every result is checked against this before it is stored or served."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class _Exact(BaseModel):
    model_config = ConfigDict(extra="forbid")


Outcome = Literal["SUPPORTS", "CLEARED", "NOT_TESTABLE", "SYMPTOM"]


class SuspectRecord(_Exact):
    verdict: Literal["CONFIRMED", "PLAUSIBLE", "OPEN", "NOT_TESTABLE", "UNPLACED", "SYMPTOM", "CLEARED"]
    tests: dict[str, Outcome]
    reasons: dict[str, str]
    summary: str
    name: str | None = Field(None, description="what it did and where, with its id, for a person to read")
    why: str | None = Field(None, description="its standing in one sentence, from the strongest test that decided it")
    explained_by: str | None = None
    p: float | None = Field(None, ge=0, le=1, description="chance that this suspect is a cause, learned from built incidents; it decides nothing")
    evidence: str | None = None


class Undo(_Exact):
    """The report rebuilt on the read-only copy with one thing taken out and everything else left in."""

    undo: str = Field(description="a change, or the table whose rows were repaired")
    what: str
    suspects: list[str] = Field(description="the changes taken out; empty when rows were repaired")
    total: float | None = Field(description="null when the report does not build that way")
    within_pct: float = Field(ge=0, description="0 for an exact replay, otherwise how far such an estimate is usually off")
    basis: str | None = Field(default=None, description="reproduced on a copy that gives the published number, estimated from other days, or unverified")


class Explanation(_Exact):
    undone: list[str] = Field(description="empty: nothing that was tested is at fault")
    total: float | None
    belief: float = Field(ge=0, le=1)


class Repair(_Exact):
    status: str
    members: list[str]
    value: float | None = None
    residual: float | None = None
    exact: bool = False
    basis: str | None = Field(default=None, description="reproduced on a copy that gives the published number, estimated from other days, or unverified")
    support: dict[str, float] = {}
    legitimate: dict[str, Any] = {}
    amounts: dict[str, float] = {}
    undecided: list[str] = []
    worlds_compared: int = 0
    alone: list[Undo] = []
    explanations: list[Explanation] = []


class SuspectSet(_Exact):
    names: list[str]
    holds_the_cause: float = Field(ge=0, le=1)
    measured_on: str


class NextCheck(_Exact):
    check: str
    if_yes: str
    if_no: str
    bits: float = Field(ge=0)


class Claim(_Exact):
    status: Literal["VERIFIED", "ESTIMATED", "UNVERIFIED"]
    text: str
    cited: list[str]
    claim_type: str | None = None


class Event(_Exact):
    at: str
    kind: Literal["change", "failure", "alert"]
    what: str
    suspect: str | None = None


class CourtEvidence(_Exact):
    id: str = Field(pattern=r"^E\d+$")
    kind: str
    detail: Any
    taint: Literal["untrusted", "computed"]


class Closure(_Exact):
    passed: bool
    reasons: list[str]


class Reference(_Exact):
    kind: str
    value: float | None = None
    within: float | None = Field(None, ge=0, description="how far a sound report may be from it, as a share")


class Incident(_Exact):
    """What the alert was about, as the platform reported it."""

    day: str
    report: str
    metric: str | None = None
    reported: float | None = Field(None, description="null when the report was not built")
    kind: str
    alerted_at: str


class Lead(_Exact):
    kind: str
    id: str
    summary: str
    file: str | None = None
    commit: str | None = None


class Reading(_Exact):
    """How an incident in a format of its own was understood."""

    read: Any = None
    understood: dict[str, int]
    assumed: list[str] | None = None
    not_used: list[str] | None = None


class CourtPackage(_Exact):
    """verdict NOT_RUN means that nothing was tested; then only the fields above `lead` are filled."""

    verdict: Literal["ROOT_CAUSE", "LIKELY_CAUSE", "INSUFFICIENT_EVIDENCE", "FALSE_ALARM", "NOT_RUN"]
    root: str | None
    band: Literal["HIGH", "MEDIUM", "LOW"]
    confidence: float = Field(ge=0, le=1)
    suspects: dict[str, SuspectRecord]
    timeline: list[Event]
    evidence: list[CourtEvidence]
    missing_evidence: list[str]
    error: str | None = None
    remedy_error: str | None = None
    lead: Lead | None = None
    incident: Incident | None = None
    entry_point: str | None = None
    why: str | None = None
    domain: str | None = None
    outcome: Literal["VERIFIED", "PARTIAL", "INCONCLUSIVE", "NO_CORRUPTION_FOUND"] | None = None
    calibrated_p: float | None = Field(None, ge=0, le=1, description="how often an answer like this one was right on built incidents")
    suspect_set: SuspectSet | None = None
    closure: Closure | None = None
    reference: Reference | None = None
    severity: dict[str, Any] | None = None
    causal_chain: list[str] = []
    blast_radius: list[str] = []
    dependency_graph: list[dict[str, Any]] = Field([], description="who asks whom in a service incident, read from the requests, with how many requests")
    rebuild: list[str] = []
    causes: list[str] = Field([], description="the named cause first, then every other suspect the repair cannot do without")
    first_affected: str | None = None
    others_confirmed: list[str] = []
    others_plausible: list[str] = []
    repair: Repair | None = None
    attribution: dict[str, Any] | None = None
    uncertainty_bits: float | None = None
    next_checks: list[NextCheck] = []
    verification: list[dict[str, Any]] = []
    claims: list[Claim] = []
    confidence_caps: list[dict[str, Any]] = []
    tool_failures: list[str] = []
    injection_flags: list[str] = []
    secrets_masked: int = 0
    write_attempts: list[str] = []
    alert_groups: list[list[str]] = []
    draft_playbook: dict[str, Any] | None = None
    reading: Reading | None = None
    replay_scope: dict[str, Any] | None = None
    model_proposed: dict[str, list[str]] | None = None
    run: dict[str, Any] | None = None
    usage: dict[str, Any] | None = None
    within_budget: bool | None = None
