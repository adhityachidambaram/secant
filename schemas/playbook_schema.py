from __future__ import annotations

import re
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PlaybookStatus(StrEnum):
    ACTIVE = "active"
    PROPOSED_NOT_APPLIED = "proposed_not_applied"


class PlaybookStep(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step_id: str
    tool_name: str
    purpose: str
    required: bool = True


class CourtRules(BaseModel):
    """Generic platform knowledge the Court uses for this class. Never an incident id, a table name or an expected answer."""

    model_config = ConfigDict(extra="forbid")

    domain: str
    family: str
    patterns: list[str] = Field(default_factory=list)
    shared_by: Literal["", "region", "api", "account"] = ""
    suspect_kinds: list[str] = Field(default_factory=list)
    fixes: list[str] = Field(default_factory=list)
    validate_with: str = Field(default="a person checks", alias="validate")
    link_words: list[str] = Field(default_factory=list)
    gives: list[str] = Field(default_factory=list, description="Words of a change that only hands out what this class of error says is missing. Such a change cannot cause it.")
    takes: list[str] = Field(default_factory=list, description="Words that say the change also took something away.")

    @field_validator("patterns")
    @classmethod
    def _compiles(cls, patterns: list[str]) -> list[str]:
        for pattern in patterns:
            re.compile(pattern)
        return patterns

    @field_validator("link_words", "gives", "takes", mode="before")
    @classmethod
    def _words(cls, words: list) -> list[str]:
        return [str(w).lower() for w in words or []]


class Playbook(BaseModel):
    model_config = ConfigDict(extra="forbid")

    class_id: str
    name: str
    description: str
    status: PlaybookStatus = PlaybookStatus.ACTIVE
    min_independent_sources: int = Field(default=2, ge=1)
    confidence_cap: float = Field(default=1.0, ge=0.0, le=1.0)
    detection_signals: list[str] = Field(default_factory=list)
    # Generic platform terms for this class, used only to route an alert. Never incident ids, table names or answers.
    vocabulary: list[str] = Field(default_factory=list)
    initial_hypotheses: list[str] = Field(default_factory=list)
    # One evidence check per hypothesis, by name from harness.checks.CHECKS; empty means the Court decides.
    hypothesis_checks: list[str] = Field(default_factory=list)
    investigation_steps: list[PlaybookStep] = Field(default_factory=list)
    falsification_checks: list[str] = Field(default_factory=list)
    is_fallback: bool = False
    mode: Literal["depth_first", "breadth_first"] = "depth_first"
    court: CourtRules | None = None
