from __future__ import annotations

import hashlib
import time

from dual_llm.llm_client import PROMPTS_DIR, PROMPTS_SENT, _model_config, reset_usage, resolved_model, usage
from schemas.reasoning_trace import UsageMetrics


class UsageTracker:
    """What this run used: tool calls, tokens, time, and the exact model and prompts it was allowed to call."""

    def __init__(self, limits: dict) -> None:
        cfg = _model_config()
        self._limits = limits
        reset_usage(self._limits["max_tokens_total"])
        provider, model_id = resolved_model()  # one model setting: config, overridden only by SECANT_* env vars
        self._start = time.monotonic()
        self._cpu_start = time.process_time()
        prompt_hashes: dict[str, str] = {}
        for name in PROMPTS_SENT:
            prompt_hashes[f"{name}.md"] = hashlib.sha256((PROMPTS_DIR / f"{name}.md").read_bytes()).hexdigest()[:16]

        self.metrics = UsageMetrics(
            provider=provider,
            model_id=model_id,
            temperature=float(cfg.get("temperature", 0.0)),
            seed=int(cfg.get("seed", 42)),
            prompt_hashes=prompt_hashes,
        )

    def record_tool_call(self, blocked: bool = False) -> None:
        self.metrics.total_tool_calls += 1
        if blocked:
            self.metrics.blocked_tool_calls += 1

    def record_loopback(self) -> None:
        self.metrics.loopback_count += 1

    def budget_spent(self) -> str | None:
        """None while calls may continue, otherwise which limit was reached."""
        if self.metrics.total_tool_calls >= self._limits["max_tool_calls"]:
            return "tool-call budget reached"
        if time.monotonic() - self._start >= self._limits["wall_clock_seconds"]:
            return "wall-clock budget reached"
        return None

    def finalize(self) -> UsageMetrics:
        self.metrics.total_tokens, self.metrics.llm_calls_answered = usage()
        self.metrics.wall_clock_seconds = round(time.monotonic() - self._start, 4)
        self.metrics.process_cpu_seconds = round(time.process_time() - self._cpu_start, 4)
        try:
            import resource
            import sys
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            self.metrics.process_peak_rss_mib = round(rss / (1024 ** 2 if sys.platform == "darwin" else 1024), 2)
        except ImportError:
            pass
        return self.metrics
