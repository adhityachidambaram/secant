"""The only door to a model. Every call is counted against its own run's token budget, and no answer is ever required:
with no model configured, or one that fails, the caller gets None and carries on with its rules."""
from __future__ import annotations

import json
import logging
import math
import os
from contextvars import ContextVar
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from schemas.evidence import EvidenceRecord, HypothesisRecord


PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
PROMPTS_SENT = ("planner_v1", "extractor_v1", "diagnose_v1", "linker_v1")
CONFIG_FILE = Path(__file__).resolve().parent.parent / "config" / "model_config.yaml"
log = logging.getLogger("secant.model")


@dataclass
class _Usage:
    tokens: int = 0
    answered: int = 0
    limit: int | None = None

    @property
    def spent(self) -> bool:
        return self.limit is not None and self.tokens >= self.limit


_USAGE: ContextVar[_Usage | None] = ContextVar("secant_model_usage", default=None)


@lru_cache(maxsize=None)
def load_prompt(name: str) -> str:
    return (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8").strip()


def _counter() -> _Usage:
    """This run's counter. Runs in other threads have their own, so incidents side by side never share a budget."""
    counter = _USAGE.get()
    if counter is None:
        _USAGE.set(counter := _Usage())
    return counter


def reset_usage(token_limit: int | None = None) -> None:
    _USAGE.set(_Usage(limit=token_limit))


def usage() -> tuple[int, int]:
    return _counter().tokens, _counter().answered


def parse_json(text: str) -> Any:
    return json.loads(text.strip().strip("`").removeprefix("json").strip())


def _model_config() -> dict:
    """One source for the model: config/model_config.yaml, overridden only by SECANT_MODEL_ID and SECANT_LLM_PROVIDER."""
    return yaml.safe_load(CONFIG_FILE.read_text(encoding="utf-8")) or {}


def resolved_model() -> tuple[str, str]:
    """(provider, model_id) actually used, so the usage declaration names the model that ran."""
    cfg = _model_config()
    model = (os.environ.get("SECANT_MODEL_ID", "") or str(cfg.get("model_id", ""))).strip()
    provider = (os.environ.get("SECANT_LLM_PROVIDER", "") or str(cfg.get("provider", "gemini"))).strip().lower()
    return provider, model


def _httpx():
    import httpx  # imported only when a model is actually called, so tests and the Court run without it
    return httpx


def _failures() -> tuple[type[Exception], ...]:
    """Everything a missing, slow or confused model can raise: transport errors, and answers without the expected fields."""
    return (_httpx().HTTPError, ValueError, KeyError, IndexError, TypeError)


@lru_cache(maxsize=1)
def _local_client():
    return _httpx().Client()


def _ollama_url() -> str:
    return os.environ.get("SECANT_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")


def _call_ollama(prompt: str, model_id: str) -> tuple[str | None, int]:
    cfg = _model_config()
    try:
        resp = _local_client().post(
            f"{_ollama_url()}/api/generate",
            json={"model": model_id, "prompt": prompt, "stream": False, "keep_alive": "15m",
                  "options": {"temperature": 0.0, "seed": cfg.get("seed", 42), "num_predict": 400, "num_ctx": int(cfg.get("context_tokens", 8192))}},
            timeout=float(cfg.get("timeout_seconds", 60)),
        )
        resp.raise_for_status()
        data = resp.json()
        tokens = int(data.get("eval_count", 0)) + int(data.get("prompt_eval_count", 0))
        return data.get("response"), tokens
    except _failures() as exc:
        log.info("no model answer: %s", type(exc).__name__)
        return None, 0


def _call_llm(prompt: str, model_id: str | None = None) -> tuple[str | None, int]:
    """Every model call goes through here, so tokens are counted once and the per-incident budget holds."""
    counter = _counter()
    if counter.spent:
        return None, 0
    text, tokens = _dispatch(prompt, model_id)
    counter.tokens += tokens
    counter.answered += int(text is not None)
    return text, tokens


def option_probabilities(prompt: str, letters: list[str]) -> dict[str, float] | None:
    """The model's probability for each option letter as its next token. A provider that gives no token probabilities
    falls back to the letter it answers. None when no model answers or the token budget is spent."""
    counter = _counter()
    if counter.spent:
        return None
    provider, model = resolved_model()
    if provider != "ollama":
        answer = (_call_llm(prompt)[0] or "").strip()[:1].upper()
        return {answer: 1.0} if answer in letters else None
    try:
        resp = _local_client().post(
            f"{_ollama_url()}/api/generate",
            json={"model": model, "prompt": prompt, "stream": False, "keep_alive": "15m", "logprobs": True, "top_logprobs": 20,
                  "options": {"temperature": 0.0, "num_predict": 1, "num_ctx": int(_model_config().get("context_tokens", 8192))}},
            timeout=float(_model_config().get("timeout_seconds", 60)),
        )
        resp.raise_for_status()
        data = resp.json()
        ranked = data["logprobs"][0]["top_logprobs"]
    except _failures() as exc:
        log.info("no model answer: %s", type(exc).__name__)
        return None
    counter.tokens += int(data.get("eval_count", 0)) + int(data.get("prompt_eval_count", 0))
    counter.answered += 1
    probs: dict[str, float] = {}
    for item in ranked:
        letter = item["token"].strip(" .(")
        if letter in letters:
            probs[letter] = probs.get(letter, 0.0) + math.exp(item["logprob"])
    total = sum(probs.values())
    return {k: v / total for k, v in probs.items()} if total else None


def _dispatch(prompt: str, model_id: str | None) -> tuple[str | None, int]:
    provider, configured = resolved_model()
    resolved_model_id = (model_id or configured).strip()
    if not resolved_model_id:
        return None, 0
    if provider == "ollama":
        return _call_ollama(prompt, resolved_model_id)

    api_key = os.environ.get("SECANT_API_KEY", "").strip()
    if not api_key:
        return None, 0

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{resolved_model_id}:generateContent"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.0},
    }
    try:
        resp = _httpx().post(url, json=body, headers={"x-goog-api-key": api_key}, timeout=20.0)
        resp.raise_for_status()
        data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        tokens = data.get("usageMetadata", {}).get("totalTokenCount", 0)
        return text, int(tokens)
    except _failures() as exc:
        log.info("no model answer: %s", type(exc).__name__)
        return None, 0


def choose_next_tools(
    available_tools: list[str],
    hypotheses: list[HypothesisRecord],
    max_tools: int = 2,
) -> list[str]:
    """Ask the model to pick up to max_tools read-only tools when rules confirm nothing."""
    hyp_text = "\n".join(f"- {h.hypothesis_id}: {h.statement} ({h.status.value})" for h in hypotheses)
    prompt = (
        f"{load_prompt('planner_v1')}\n\nAvailable read-only tools: {available_tools}\n"
        f"Current hypotheses:\n{hyp_text}\n"
        f"Choose up to {max_tools} tools to call next."
    )
    text, _ = _call_llm(prompt)
    if not text:
        return []
    try:
        parsed = parse_json(text)
    except ValueError:
        return []
    return [t for t in dict.fromkeys(parsed) if isinstance(t, str) and t in available_tools][:max_tools] if isinstance(parsed, list) else []


def review_evidence_with_llm(
    evidence_store: dict[str, EvidenceRecord],
    hypotheses: list[HypothesisRecord],
) -> dict[str, Any] | None:
    """Optional model review over redacted, non-injection-flagged evidence. Accepted only if quote exists verbatim."""
    safe_evs = [
        ev for ev in evidence_store.values()
        if not ev.injection_flagged
    ]
    if not safe_evs:
        return None

    ev_summary = json.dumps(
        [{"evidence_id": e.evidence_id, "tool": e.tool_name, "snippet": e.raw_snippet} for e in safe_evs],
        indent=2,
    )
    text, _ = _call_llm(f"{load_prompt('diagnose_v1')}\n\n{ev_summary}")
    if not text:
        return None
    try:
        parsed = parse_json(text)
    except ValueError:
        return None
    if not isinstance(parsed, dict):
        return None
    source, quote = evidence_store.get(str(parsed.get("evidence_id"))), str(parsed.get("quote") or "")
    return parsed if source and quote and quote in source.raw_snippet else None
