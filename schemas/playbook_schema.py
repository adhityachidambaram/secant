from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PlaybookStatus(StrEnum):
    ACTIVE = "active"
    PROPOSED_NOT_APPLIED = "proposed_not_applied"


class PlaybookStep(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step_id: str
    tool_name: str
    purpose: str
    required: bool = True


class Playbook(BaseModel):
    model_config = ConfigDict(extra="forbid")

    class_id: str
    name: str
    description: str
    status: PlaybookStatus = PlaybookStatus.ACTIVE
    min_independent_sources: int = Field(default=2, ge=1)
    confidence_cap: float = Field(default=1.0, ge=0.0, le=1.0)
    detection_signals: list[str] = Field(default_factory=list)
    initial_hypotheses: list[str] = Field(default_factory=list)
    # One evidence check per hypothesis, by name from harness.checks.CHECKS; empty means the Court decides.
    hypothesis_checks: list[str] = Field(default_factory=list)
    investigation_steps: list[PlaybookStep] = Field(default_factory=list)
    falsification_checks: list[str] = Field(default_factory=list)
    is_fallback: bool = False
    mode: Literal["depth_first", "breadth_first"] = "depth_first"
