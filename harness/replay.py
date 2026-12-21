from __future__ import annotations

import argparse
import json
from pathlib import Path

from schemas.reasoning_trace import ReasoningTrace


def replay_trace(trace_path: str | Path) -> ReasoningTrace:
    """Zero-token deterministic snapshot replay requiring no API key."""
    data = json.loads(Path(trace_path).read_text(encoding="utf-8"))
    trace = ReasoningTrace.model_validate(data)
    print(f"[REPLAY] trace_id={trace.trace_id} bundle_id={trace.bundle_id}")
    print(f"[REPLAY] steps={len(trace.steps)} audit_entries={len(trace.audit_log)} tokens={trace.usage.total_tokens}")
    for step in trace.steps:
        print(f"  [{step.step_index:02d}] {step.phase}: {step.action} (evidence={step.evidence_ids})")
    return trace


def main() -> None:
    parser = argparse.ArgumentParser(description="Secant zero-token deterministic trace replay")
    parser.add_argument("--trace", required=True, help="Path to reasoning_trace.json")
    args = parser.parse_args()
    replay_trace(args.trace)


if __name__ == "__main__":
    main()
