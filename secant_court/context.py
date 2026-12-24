"""State of one investigation: its query budget, answers already computed, refused statements and progress listener.
Every incident owns one, so several can run side by side without sharing a counter or a log line."""
from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field

MAX_QUERIES, QUERIES_PER_TABLE = 400, 10
BUDGET_SECONDS = 900
REPLAY_SECONDS = 20


@dataclass
class RunContext:
    max_queries: int = MAX_QUERIES
    max_seconds: float = BUDGET_SECONDS
    replay_seconds: float = REPLAY_SECONDS
    listen: Callable[[dict], None] | None = None
    queries: int = 0
    replays: int = 0
    repeats: int = 0
    over_budget: int = 0
    stopped: int = 0
    write_attempts: list[str] = field(default_factory=list)
    answers: dict = field(default_factory=dict)
    started: float = field(default_factory=time.monotonic)

    def make_room_for(self, tables: int) -> None:
        """The first look asks about five questions per table. On a large platform it must not use up what the deciding test needs; time stays the hard limit."""
        self.max_queries += QUERIES_PER_TABLE * tables

    def spend(self) -> bool:
        """Take one query from the budget. False when the query or time limit is reached, and the caller must not run it."""
        if self.queries >= self.max_queries or time.monotonic() - self.started >= self.max_seconds:
            self.over_budget += 1
            return False
        self.queries += 1
        return True

    def tell(self, stage: str, **detail) -> None:
        if self.listen:
            self.listen(dict(stage=stage, **detail))
