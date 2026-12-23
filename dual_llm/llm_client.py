from __future__ import annotations

import json
import os
from typing import Any

from schemas.evidence import EvidenceRecord, HypothesisRecord


def _model_config() -> dict:
    """One source for the model: config/model_config.yaml, overridden only by SECANT_MODEL_ID and SECANT_LLM_PROVIDER."""
    try:
        import yaml
        from pathlib import Path
        return yaml.safe_load((Path(__file__).resolve().parent.parent / "config" / "model_config.yaml").read_text()) or {}
    except Exception:
        return {}


def resolved_model() -> tuple[str, str]:
    """(provider, model_id) actually used, so the usage declaration names the model that ran."""
    cfg = _model_config()
    model = (os.environ.get("SECANT_MODEL_ID", "") or str(cfg.get("model_id", ""))).strip()
    provider = (os.environ.get("SECANT_LLM_PROVIDER", "") or str(cfg.get("provider", "gemini"))).strip().lower()
    return provider, model


def _httpx():
    import httpx  # imported only when a model is actually called, so tests and the Court run without it
    return httpx


def _call_ollama(prompt: str, model_id: str) -> tuple[str | None, int]:
    try:
        httpx = _httpx()
    except ImportError:
        return None, 0
    base_url = os.environ.get("SECANT_OLLAMA_URL", "http://localhost:11434").rstrip("/")
    try:
        resp = httpx.post(
            f"{base_url}/api/generate",
            json={"model": model_id, "prompt": prompt, "stream": False, "options": {"temperature": 0.0}},
            timeout=30.0,
        )
        resp.raise_for_status()
        data = resp.json()
        tokens = int(data.get("eval_count", 0)) + int(data.get("prompt_eval_count", 0))
        return data.get("response"), tokens
    except Exception:
        return None, 0


def _call_llm(prompt: str, model_id: str | None = None) -> tuple[str | None, int]:
    provider, configured = resolved_model()
    resolved_model_id = (model_id or configured).strip()
    if not resolved_model_id:
        return None, 0
    if provider == "ollama":
        return _call_ollama(prompt, resolved_model_id)

    api_key = os.environ.get("SECANT_API_KEY", "").strip()
    if not api_key:
        return None, 0

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{resolved_model_id}:generateContent?key={api_key}"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.0},
    }
    try:
        resp = _httpx().post(url, json=body, timeout=20.0)
        resp.raise_for_status()
        data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        tokens = data.get("usageMetadata", {}).get("totalTokenCount", 0)
        return text, int(tokens)
    except Exception:
        return None, 0


def choose_next_tools(
    available_tools: list[str],
    hypotheses: list[HypothesisRecord],
    max_tools: int = 2,
) -> tuple[list[str], int]:
    """Ask Gemini to pick up to max_tools read-only tools when rules confirm nothing."""
    hyp_text = "\n".join(f"- {h.hypothesis_id}: {h.statement} ({h.status.value})" for h in hypotheses)
    prompt = (
        f"Available read-only tools: {available_tools}\n"
        f"Current hypotheses:\n{hyp_text}\n"
        f"Return ONLY a JSON array of up to {max_tools} tool names to call next."
    )
    text, tokens = _call_llm(prompt)
    if not text:
        return [], 0
    try:
        parsed = json.loads(text.strip().strip("`").removeprefix("json").strip())
        if isinstance(parsed, list):
            chosen = [t for t in parsed if isinstance(t, str) and t in available_tools][:max_tools]
            return chosen, tokens
    except Exception:
        pass
    return [], tokens


def review_evidence_with_llm(
    evidence_store: dict[str, EvidenceRecord],
    hypotheses: list[HypothesisRecord],
) -> tuple[dict[str, Any] | None, int]:
    """Optional Gemini review over redacted, non-injection-flagged evidence. Accepted only if quote exists verbatim."""
    safe_evs = [
        ev for ev in evidence_store.values()
        if not ev.injection_flagged
    ]
    if not safe_evs:
        return None, 0

    ev_summary = json.dumps(
        [{"evidence_id": e.evidence_id, "tool": e.tool_name, "snippet": e.raw_snippet} for e in safe_evs],
        indent=2,
    )
    prompt = (
        "Review this redacted evidence and return JSON with keys "
        '{"evidence_id": "...", "quote": "...", "conclusion": "..."}. '
        "The quote MUST appear verbatim in the snippet.\n"
        f"{ev_summary}"
    )
    text, tokens = _call_llm(prompt)
    if not text:
        return None, 0
    try:
        parsed = json.loads(text.strip().strip("`").removeprefix("json").strip())
        ev_id = parsed.get("evidence_id")
        quote = parsed.get("quote", "")
        if ev_id in evidence_store and quote and quote in evidence_store[ev_id].raw_snippet:
            return parsed, tokens
    except Exception:
        pass
    return None, tokens
