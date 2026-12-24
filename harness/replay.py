from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from schemas.problems import in_one_line
from schemas.reasoning_trace import ReasoningTrace, TraceStep


class TamperedTraceError(RuntimeError):
    """Raised when a recorded step no longer matches its hash."""


def step_digest(step: TraceStep, prev: str) -> str:
    body = json.dumps([step.step_index, step.phase, step.action, step.tool_name, step.args_hash, step.evidence_ids, step.notes, prev], default=str)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def verify_chain(trace: ReasoningTrace) -> None:
    prev = "0" * 64
    for step in trace.steps:
        if step.prev_hash != prev or step.step_hash != step_digest(step, prev):
            raise TamperedTraceError(f"step {step.step_index} does not match its recorded hash")
        prev = step.step_hash


def replay_trace(trace_path: str | Path) -> ReasoningTrace:
    """Verify the hash chain of a recorded trace and print its steps. Calls no model and recomputes no diagnosis."""
    data = json.loads(Path(trace_path).read_text(encoding="utf-8"))
    trace = ReasoningTrace.model_validate(data)
    verify_chain(trace)
    print("[REPLAY] hash chain verified")
    print(f"[REPLAY] trace_id={trace.trace_id} bundle_id={trace.bundle_id}")
    print(f"[REPLAY] steps={len(trace.steps)} audit_entries={len(trace.audit_log)} tokens={trace.usage.total_tokens}")
    for step in trace.steps:
        print(f"  [{step.step_index:02d}] {step.phase}: {step.action} (evidence={step.evidence_ids})")
    return trace


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Secant zero-token deterministic trace replay")
    parser.add_argument("--trace", required=True, help="Path to reasoning_trace.json")
    args = parser.parse_args(argv)
    try:
        replay_trace(args.trace)
    except ValidationError as exc:
        print(f"[REPLAY] stopped: {args.trace} is not a trace: {in_one_line(exc)}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(f"[REPLAY] stopped: {args.trace} is not valid JSON: {exc}", file=sys.stderr)
        return 2
    except (OSError, UnicodeDecodeError, TamperedTraceError) as exc:
        print(f"[REPLAY] stopped: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
