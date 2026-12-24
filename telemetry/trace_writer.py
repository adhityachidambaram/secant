"""Write what one run produced. Each file appears complete or not at all."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from schemas.approval_package import ApprovalPackage
from schemas.evidence import EvidenceRecord
from schemas.reasoning_trace import ReasoningTrace


def folder_name(incident_id: str) -> str:
    """A bundle names itself, so its id is only ever used as one plain folder name, never as a path."""
    return re.sub(r"[^A-Za-z0-9._-]+", "_", incident_id).strip("._")[:80] or "incident"


def write_atomic(path: Path, text: str) -> None:
    draft = path.with_name(f".{path.name}.{os.getpid()}.part")
    draft.write_text(text, encoding="utf-8", newline="\n")
    draft.replace(path)


def write_outputs(out_dir: str | Path, package: ApprovalPackage, trace: ReasoningTrace, evidence_store: dict[str, EvidenceRecord],
                  html_content: str | None = None) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    files = {
        "approval_package.json": package.model_dump_json(indent=2),
        "reasoning_trace.json": trace.model_dump_json(indent=2),
        "evidence_store.json": json.dumps({k: v.model_dump(mode="json") for k, v in evidence_store.items()}, indent=2),
        "usage.json": trace.usage.model_dump_json(indent=2),
    }
    if html_content is not None:
        files["approval_package.html"] = html_content
    for name, text in files.items():
        write_atomic(out / name, text)
    return out
