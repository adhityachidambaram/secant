from __future__ import annotations

import json

from pydantic import BaseModel, ConfigDict, Field

from dual_llm.llm_client import _call_llm
from schemas.playbook_schema import Playbook


class PlannedToolCall(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool_name: str
    kwargs: dict[str, str | int] = Field(default_factory=dict)
    purpose: str


def plan_next_calls(
    playbook: Playbook,
    target_component: str,
    edn_node: str | None = None,
    already_called: set[str] | None = None,
) -> list[PlannedToolCall]:
    """P-LLM: sees only structured playbook state and DAG IDs, never raw untrusted text."""
    called = already_called or set()
    focus = edn_node or target_component
    calls: list[PlannedToolCall] = []

    for step in playbook.investigation_steps:
        if step.tool_name in called:
            continue
        kwargs: dict[str, str | int] = {}
        if step.tool_name in ("get_logs", "get_metrics", "read_config"):
            kwargs["component"] = focus
        elif step.tool_name == "get_metadata":
            kwargs["entity_id"] = focus
        elif step.tool_name == "get_lineage":
            kwargs["target_node"] = target_component
        elif step.tool_name == "read_source_data":
            kwargs["table"] = focus
        calls.append(
            PlannedToolCall(
                tool_name=step.tool_name,
                kwargs=kwargs,
                purpose=step.purpose,
            )
        )

    if len(calls) > 1:
        prompt = (
            f"Target component: {target_component}, EDN: {edn_node}. "
            f"Available planned calls: {[c.tool_name for c in calls]}. "
            "Return ONLY a JSON array of tool names ordered by priority."
        )
        text, _ = _call_llm(prompt)
        if text:
            try:
                order = json.loads(text.strip().strip("`").removeprefix("json").strip())
                if isinstance(order, list):
                    rank = {name: i for i, name in enumerate(order) if isinstance(name, str)}
                    calls.sort(key=lambda c: rank.get(c.tool_name, len(calls)))
            except Exception:
                pass
    return calls
