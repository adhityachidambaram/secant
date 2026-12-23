from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import yaml

from schemas.approval_package import ObserveResult
from schemas.incident_bundle import IncidentBundle

MIN_CLASS_SCORE = 0.7
_STOP = {"the", "a", "an", "of", "to", "in", "on", "and", "or", "is", "was", "for", "by", "with", "from", "that", "this", "it", "as", "at"}


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9_]+", text.lower().replace("-", "_")) if t not in _STOP and len(t) > 1}


@lru_cache(maxsize=4)
def _playbook_profiles(playbooks_dir: str = "playbooks") -> dict[str, set[str]]:
    """Build a vocabulary per failure class from the playbook YAML files themselves.

    New failure classes are picked up by dropping in a YAML file: no code change and
    no keyword table to edit.
    """
    profiles: dict[str, set[str]] = {}
    for path in sorted(Path(playbooks_dir).glob("*.yaml")):
        if path.stem == "fallback":
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        parts = [data.get("name", ""), data.get("description", "")]
        parts += [str(s).replace("_", " ") for s in data.get("detection_signals", [])]
        parts += [str(h) for h in data.get("initial_hypotheses", [])]
        parts += [str(s.get("purpose", "")) for s in data.get("investigation_steps", [])]
        profiles[data.get("class_id", path.stem)] = _tokens(" ".join(parts))
    return profiles


def _structural_hints(bundle: IncidentBundle) -> dict[str, float]:
    """Evidence-based boosts from typed bundle structure rather than wording."""
    hints: dict[str, float] = {}
    for node in bundle.lineage_nodes:
        fp, prior = node.schema_fingerprint, node.prior_healthy_fingerprint
        if fp and prior and fp != prior:
            hints["02_schema_contract_change"] = hints.get("02_schema_contract_change", 0) + 3.0
    return hints


def classify_signal(bundle: IncidentBundle, playbooks_dir: str = "playbooks") -> tuple[str, float]:
    sig = bundle.signal
    text_tokens = _tokens(f"{sig.title} {sig.description} {sig.source_system} {sig.component}")
    scores: dict[str, float] = {}
    for class_id, vocab in _playbook_profiles(playbooks_dir).items():
        if not vocab:
            continue
        overlap = len(text_tokens & vocab)
        scores[class_id] = overlap / (len(vocab) ** 0.5)
    for class_id, boost in _structural_hints(bundle).items():
        scores[class_id] = scores.get(class_id, 0.0) + boost
    if not scores:
        return "fallback", 0.0
    best = max(scores, key=lambda k: (scores[k], k))
    if scores[best] < MIN_CLASS_SCORE:
        return "fallback", scores[best]
    return best, scores[best]


def _is_false_alarm(bundle: IncidentBundle) -> bool:
    """A false alarm needs evidence: the independent reference agrees (within 0.5%), or a recovery was recorded,
    and no node on the path failed. Low severity alone is not evidence (removed Dec 23)."""
    sig = bundle.signal
    unhealthy = [n for n in bundle.lineage_nodes if n.status in ("FAILED", "DEGRADED")]
    ref = bundle.reference or {}
    observed = sig.metrics.get("observed")
    expected = ref.get("expected")
    if isinstance(observed, (int, float)) and isinstance(expected, (int, float)) and expected:
        return abs(observed - expected) / abs(expected) < 0.005 and not unhealthy
    return bool(sig.metrics.get("self_recovered")) and not unhealthy


def run_observe(bundle: IncidentBundle) -> ObserveResult:
    sig = bundle.signal
    is_false_alarm = _is_false_alarm(bundle)
    matched_class, score = classify_signal(bundle)

    first_comp = sig.component
    for node in bundle.lineage_nodes:
        if node.status in ("FAILED", "DEGRADED"):
            first_comp = node.node_id
            break

    return ObserveResult(
        is_false_alarm=is_false_alarm,
        grouped_alert_ids=[sig.signal_id, *sig.related_alerts],
        failure_class=matched_class,
        severity=sig.severity,
        first_affected_component=first_comp,
        rationale=(
            "Transient self-recovered signal with no unhealthy lineage node; skipping deep investigation."
            if is_false_alarm
            else f"Classified as {matched_class} (playbook-vocabulary score {score:.2f}) from signal '{sig.title}'."
        ),
    )
