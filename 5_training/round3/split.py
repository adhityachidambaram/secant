"""Which outage is on which side. The words are in SPLIT.md, written before the first training run."""
KEPT_KINDS = ("poison_item", "memory_spike", "disk_slow", "cache_stampede", "slow_replica", "growing_scan", "deadlocks", "cut_answers",
              "hot_key", "bloated_request", "oom_restart", "write_errors", "lock_convoy", "stale_config", "cert_errors", "queue_overflow")
KEPT_SYSTEM = "tt"  # Train Ticket, in every part of RCAEval


def side(source: str, kind: str, seed: int = 0, system: str = "") -> str:
    """'learn' or 'choose'. The final recordings live in a folder that nothing here reads."""
    if source == "drawn":
        return "choose" if kind in KEPT_KINDS or seed >= 8000 else "learn"
    if source == "kit":
        return "choose" if system == "round5" else "learn"
    if source == "rcaeval":
        return "choose" if system == KEPT_SYSTEM else "learn"
    if source == "simulated":
        return "learn"
    raise ValueError(source)
