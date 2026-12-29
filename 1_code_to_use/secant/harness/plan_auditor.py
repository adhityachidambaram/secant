from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from schemas.reasoning_trace import PlanAuditEntry


class PlanAuditor:
    """Records planned vs. executed tool calls, blocked writes, and cycle blocks."""

    def __init__(self) -> None:
        self.entries: list[PlanAuditEntry] = []

    def record(
        self,
        tool_name: str,
        args_hash: str,
        status: Literal["executed", "blocked_write", "blocked_cycle", "failed"],
        reason: str = "",
    ) -> PlanAuditEntry:
        entry = PlanAuditEntry(
            tool_name=tool_name,
            args_hash=args_hash,
            status=status,
            reason=reason,
            timestamp=datetime.now(timezone.utc),
        )
        self.entries.append(entry)
        return entry
