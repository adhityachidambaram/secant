"""P-LLM: chooses the order of read-only calls from structure alone.

The prompt holds tool names, playbook purposes and yes/no facts. It never holds a component, table or job name: those come from the
bundle, so they can carry planted text. Code fills the names in after the plan is made."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from dual_llm.llm_client import _call_llm, load_prompt, parse_json
from schemas.playbook_schema import Playbook

LINEAGE = "get_lineage"
_FOCUS_ARGUMENT = {"get_logs": "component", "get_metrics": "component", "read_config": "component", "get_metadata": "entity_id", "read_source_data": "table"}


class PlannedToolCall(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool_name: str
    kwargs: dict[str, str | int] = Field(default_factory=dict)
    purpose: str


def tool_kwargs(tool_name: str, target_component: str, edn_node: str | None = None) -> dict[str, str | int]:
    if tool_name == LINEAGE:
        return {"target_node": target_component}
    argument = _FOCUS_ARGUMENT.get(tool_name)
    return {argument: edn_node or target_component} if argument else {}


def plan_next_calls(
    playbook: Playbook,
    target_component: str,
    edn_node: str | None = None,
    already_called: set[tuple[str, str]] | None = None,
    uninspected_upstream: bool = False,
) -> list[PlannedToolCall]:
    """The playbook's steps that have not run yet. A step already run for the alerted component runs again for the earlier divergent
    one once lineage finds it, and an uninspected upstream path always adds a lineage call."""
    done = already_called or set()
    steps = [(s.tool_name, s.purpose) for s in playbook.investigation_steps]
    if uninspected_upstream and not any(name == LINEAGE for name, _ in steps):
        steps.append((LINEAGE, "the path above the alert has not been inspected"))
    calls = [PlannedToolCall(tool_name=name, kwargs=kwargs, purpose=purpose) for name, purpose in steps
             if (name, focus_of(kwargs := tool_kwargs(name, target_component, edn_node))) not in done]
    return _ordered(calls, found_earlier=edn_node is not None and edn_node != target_component) if len(calls) > 1 else calls


def focus_of(kwargs: dict[str, str | int]) -> str:
    return next((str(v) for v in kwargs.values()), "")


def _ordered(calls: list[PlannedToolCall], found_earlier: bool) -> list[PlannedToolCall]:
    text, _ = _call_llm(f"{load_prompt('planner_v1')}\n\nAn earlier divergent step was found above the alert: {'yes' if found_earlier else 'no'}. "
                        f"Available planned calls: {[c.tool_name for c in calls]}. Order all of them by priority.")
    try:
        order = parse_json(text) if text else None
    except ValueError:
        return calls
    if not isinstance(order, list):
        return calls
    rank = {name: i for i, name in enumerate(order) if isinstance(name, str)}
    return sorted(calls, key=lambda c: rank.get(c.tool_name, len(calls)))
