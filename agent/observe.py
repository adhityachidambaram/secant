from __future__ import annotations

import math
import re
from functools import lru_cache
from pathlib import Path

import yaml

from agent.router import FALLBACK, PLAYBOOKS_DIR
from guardrails.injection_guard import scan_for_injection
from schemas.approval_package import ObserveResult
from schemas.incident_bundle import IncidentBundle

MIN_CLASS_SCORE = 1.0
LOG_WEIGHT = 0.5
PROSE_WEIGHT = 0.2
SCHEMA_CHECK, SCHEMA_BOOST = "schema_fingerprint_changed", 3.0
_STOP = {"the", "a", "an", "of", "to", "in", "on", "and", "or", "is", "was", "for", "by", "with", "from", "that", "this", "it", "as", "at"}


def _stem(word: str) -> str:
    for suffix, repl in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if len(word) > 4 and word.endswith(suffix) and not word.endswith("ss"):
            word = word[: -len(suffix)] + repl
            break
    return word.rstrip("e") if len(word) > 4 else word


def _tokens(text: str) -> set[str]:
    return {_stem(t) for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in _STOP and len(t) > 1}


@lru_cache(maxsize=4)
def _playbook_profiles(playbooks_dir: str | Path = PLAYBOOKS_DIR) -> dict[str, dict[str, float]]:
    """Weighted terms per failure class, read from the playbook YAML files.

    A term counts for more when fewer classes use it (inverse document frequency). A new class is picked up by
    dropping in a YAML file: `vocabulary` and `detection_signals` route it, its prose helps a little.
    """
    terms: dict[str, set[str]] = {}
    prose: dict[str, set[str]] = {}
    for path in sorted(Path(playbooks_dir).glob("*.yaml")):
        if path.stem == FALLBACK:
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        class_id = data.get("class_id", path.stem)
        # without a vocabulary the detection signals carry the routing on their own
        terms[class_id] = _tokens(" ".join(map(str, data.get("vocabulary") or data.get("detection_signals", []))))
        prose[class_id] = _tokens(" ".join([data.get("name", ""), data.get("description", ""),
                                            *map(str, data.get("detection_signals", [])), *map(str, data.get("initial_hypotheses", []))]))
    n = max(len(terms), 2)

    def idf(groups: dict[str, set[str]], term: str) -> float:
        return math.log(n / sum(term in g for g in groups.values())) / math.log(n)

    return {c: {**{t: PROSE_WEIGHT * idf(prose, t) for t in prose[c]}, **{t: idf(terms, t) for t in terms[c]}} for c in terms}


def _structural_hints(bundle: IncidentBundle, playbooks_dir: str | Path) -> dict[str, float]:
    """A boost from typed structure rather than wording: tables whose schema fingerprint changed point to every class whose
    playbook checks for exactly that."""
    changed = sum(bool(n.schema_fingerprint and n.prior_healthy_fingerprint and n.schema_fingerprint != n.prior_healthy_fingerprint) for n in bundle.lineage_nodes)
    return {c: SCHEMA_BOOST * changed for c in _classes_checking(SCHEMA_CHECK, playbooks_dir)} if changed else {}


@lru_cache(maxsize=8)
def _classes_checking(check: str, playbooks_dir: str | Path) -> tuple[str, ...]:
    files = [yaml.safe_load(p.read_text(encoding="utf-8")) or {} for p in sorted(Path(playbooks_dir).glob("*.yaml"))]
    return tuple(d["class_id"] for d in files if check in (d.get("hypothesis_checks") or []))


def _component_errors(bundle: IncidentBundle) -> list[str]:
    """Error lines the alerted component logged; a line that carries instruction-like text does not steer routing."""
    logs = bundle.fixtures.get("logs", [])
    lines = [str(e.get("msg", "")) for e in logs if isinstance(e, dict) and e.get("component") == bundle.signal.component
             and str(e.get("level", "")).upper() in ("ERROR", "CRITICAL", "WARN")] if isinstance(logs, list) else []
    return [m for m in lines if not scan_for_injection(m)[0]]


def classify_signal(bundle: IncidentBundle, playbooks_dir: str | Path = PLAYBOOKS_DIR) -> tuple[str, float]:
    sig = bundle.signal
    text_tokens = _tokens(f"{sig.title} {sig.description}")
    log_tokens = _tokens(" ".join(_component_errors(bundle))) - text_tokens
    scores: dict[str, float] = {}
    for class_id, vocab in _playbook_profiles(playbooks_dir).items():
        scores[class_id] = sum(w for t, w in vocab.items() if t in text_tokens) + LOG_WEIGHT * sum(w for t, w in vocab.items() if t in log_tokens)
    for class_id, boost in _structural_hints(bundle, playbooks_dir).items():
        scores[class_id] = scores.get(class_id, 0.0) + boost
    if not scores:
        return FALLBACK, 0.0
    best = max(scores, key=lambda k: (scores[k], k))
    if scores[best] < MIN_CLASS_SCORE:
        return FALLBACK, scores[best]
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
