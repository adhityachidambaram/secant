from __future__ import annotations

import json
from pathlib import Path

from schemas.approval_package import ApprovalPackage
from schemas.evidence import EvidenceRecord
from schemas.reasoning_trace import ReasoningTrace


def write_outputs(
    out_dir: str | Path,
    package: ApprovalPackage,
    trace: ReasoningTrace,
    evidence_store: dict[str, EvidenceRecord],
    html_content: str | None = None,
) -> Path:
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    (out_path / "approval_package.json").write_text(
        package.model_dump_json(indent=2), encoding="utf-8"
    )
    (out_path / "reasoning_trace.json").write_text(
        trace.model_dump_json(indent=2), encoding="utf-8"
    )
    ev_serialized = {k: v.model_dump(mode="json") for k, v in evidence_store.items()}
    (out_path / "evidence_store.json").write_text(
        json.dumps(ev_serialized, indent=2), encoding="utf-8"
    )
    (out_path / "usage.json").write_text(
        trace.usage.model_dump_json(indent=2), encoding="utf-8"
    )
    if html_content is not None:
        (out_path / "approval_package.html").write_text(html_content, encoding="utf-8")

    return out_path
