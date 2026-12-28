"""Everything the service can be told from outside. Read once from the environment and checked before anything starts."""
from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from harness.budgets import scope_level
from schemas.problems import in_one_line

_NAMES = dict(data="SECANT_DATA", hosts="SECANT_HOSTS", https="SECANT_HTTPS", session_hours="SECANT_SESSION_HOURS", review_minutes="SECANT_REVIEW_MINUTES",
              watch_seconds="SECANT_WATCH_SECONDS", signal_seconds="SECANT_SIGNAL_SECONDS", workers="SECANT_WORKERS")


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    data: Path = Field(Path("data"), description="database, audit key and evidence; the only folder the service writes to")
    hosts: list[str] = Field(["127.0.0.1", "localhost"], description="names this service answers to")
    https: bool = Field(False, description="behind HTTPS: the session cookie is then never sent over plain HTTP")
    session_hours: float = Field(8, gt=0, le=72)
    review_minutes: float = Field(20, gt=0, le=240)
    watch_seconds: float = Field(0, ge=0, description="look for a new business day this often; 0 checks only when asked")
    signal_seconds: float = Field(10, ge=0, le=300, description="look at the servers' readings this often; 0 never looks")
    workers: int = Field(2, ge=1, le=8)
    level: int = Field(default_factory=scope_level, ge=1, le=2)
    login_attempts: int = 5
    login_window_minutes: float = 15

    @classmethod
    def from_environment(cls) -> Settings:
        given = {field: os.environ[name] for field, name in _NAMES.items() if os.environ.get(name)}
        if "hosts" in given:
            given["hosts"] = [h.strip() for h in given["hosts"].split(",") if h.strip()]
        try:
            return cls.model_validate(given)
        except ValidationError as exc:
            raise ValueError(in_one_line(exc, _NAMES)) from exc
