"""One vocabulary for run statuses, whatever orchestrator exported them."""
_SUCCESS = {"SUCCESS", "SUCCEEDED", "SUCCESSFUL", "DONE", "OK", "PASS", "PASSED", "COMPLETED", "COMPLETE", "FINISHED", "HEALTHY", "GREEN", "TRUE"}
_FAILED = {"FAILED", "FAIL", "FAILURE", "ERROR", "ERRORED", "CRASHED", "TIMED_OUT", "TIMEOUT", "ABORTED", "KILLED", "CANCELLED", "CANCELED", "BROKEN", "UNHEALTHY", "DOWN", "RED", "UP_FOR_RETRY", "FALSE"}
_SKIPPED = {"UPSTREAM_FAILED", "SKIPPED", "SKIP", "NOT_RUN", "NOT_STARTED", "QUEUED", "SCHEDULED", "PENDING", "WAITING", "BLOCKED", "REMOVED", "NO_STATUS"}
_PREFIXES = ("JOB_STATE_", "TASK_STATE_", "STATE_", "RUN_", "TASK_", "JOB_")


def normalise(status) -> str:
    """SUCCESS, FAILED, or SKIPPED (never started because something upstream failed: a consequence, not a fault)."""
    s = str(status or "UNKNOWN").strip().upper().replace(" ", "_").replace("-", "_")
    for start in _PREFIXES:
        s = s.removeprefix(start)
    return "SUCCESS" if s in _SUCCESS else "FAILED" if s in _FAILED else "SKIPPED" if s in _SKIPPED else s
