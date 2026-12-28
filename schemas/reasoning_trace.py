from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class TraceStep(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step_index: int
    phase: Literal["observe", "route", "investigate", "diagnose", "gate"]
    action: str
    tool_name: str | None = None
    args_hash: str | None = None
    evidence_ids: list[str] = Field(default_factory=list)
    notes: str = ""
    timestamp: datetime
    prev_hash: str | None = None
    step_hash: str | None = None


class PlanAuditEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool_name: str
    args_hash: str
    status: Literal["executed", "blocked_write", "blocked_cycle", "failed"]
    reason: str = ""
    timestamp: datetime


class UsageMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str = ""
    model_id: str
    temperature: float = 0.0
    seed: int = 42
    prompt_hashes: dict[str, str] = Field(default_factory=dict)
    wall_clock_seconds: float = 0.0
    process_cpu_seconds: float = 0.0
    process_peak_rss_mib: float | None = None
    court_tool_calls: int = 0
    total_tool_calls: int = 0
    blocked_tool_calls: int = 0
    total_tokens: int = 0
    loopback_count: int = 0
    llm_calls_answered: int = 0


class ReasoningTrace(BaseModel):
    model_config = ConfigDict(extra="forbid")

    trace_id: str
    bundle_id: str
    steps: list[TraceStep] = Field(default_factory=list)
    audit_log: list[PlanAuditEntry] = Field(default_factory=list)
    usage: UsageMetrics
    snapshots: dict[str, Any] = Field(default_factory=dict)
