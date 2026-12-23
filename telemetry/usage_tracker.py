from __future__ import annotations

import hashlib
import time
from pathlib import Path

import yaml

from schemas.reasoning_trace import UsageMetrics


class UsageTracker:
    def __init__(self, model_config_path: str | Path = "config/model_config.yaml") -> None:
        cfg = yaml.safe_load(Path(model_config_path).read_text(encoding="utf-8"))
        from dual_llm.llm_client import resolved_model
        provider, model_id = resolved_model()  # one model setting: config, overridden only by SECANT_* env vars
        self._start = time.monotonic()
        prompt_hashes: dict[str, str] = {}
        prompts_dir = Path("prompts")
        if prompts_dir.exists():
            for p in sorted(prompts_dir.glob("*.md")):
                prompt_hashes[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()[:16]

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

    def finalize(self) -> UsageMetrics:
        self.metrics.wall_clock_seconds = round(time.monotonic() - self._start, 4)
        return self.metrics
