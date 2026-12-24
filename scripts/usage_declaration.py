"""Write docs/usage_declaration.md from the outputs of the last run. No number in it is typed by hand."""
from __future__ import annotations

import json
from pathlib import Path


def main(outputs: str = "outputs", target: str = "docs/usage_declaration.md") -> str:
    out, rows, used = Path(outputs), [], []
    read = lambda file: json.loads(file.read_text(encoding="utf-8"))
    for result in read(out / "suite_summary.json")["results"]:
        name = result["bundle_id"]
        if result["status"] != "completed":
            rows.append(f"| `{name}` | 0 | 0 | 0 | 0 | | stopped before any tool call: {result['error'].split(':')[0].lower()} |")
            continue
        u = read(out / name / "usage.json") | dict(run=(read(out / name / "approval_package.json").get("court") or {}).get("run"))
        used.append(u)
        rows.append(f"| `{name}` | {u['total_tokens']} | {u['llm_calls_answered']} | {u['total_tool_calls']} | {u['blocked_tool_calls']} | {u['wall_clock_seconds']:.1f} | {result['confidence_band']} |")
    tokens, answered, slowest = (f(u[key] for u in used) for f, key in ((sum, "total_tokens"), (sum, "llm_calls_answered"), (max, "wall_clock_seconds")))
    setting, run = used[-1], used[-1]["run"]
    text = "\n".join([
        "# Usage and reproducibility",
        "",
        "Written by `python scripts/usage_declaration.py` from `outputs/`, after `python -m agent.run_suite`.",
        "",
        f"- **Time:** the slowest of these incidents took {slowest:.1f} seconds. The limit per incident is {run['budget_seconds'] // 60} minutes, set in `config/budgets.yaml`.",
        f"- **Model:** {f'{answered} calls were answered.' if answered else 'none answered in this run, so every verdict below was computed by code. A model is optional.'}",
        f"- **Model setting:** `config/model_config.yaml`, now provider `{setting['provider']}`, model `{setting['model_id']}`, temperature {setting['temperature']:g}, seed {setting['seed']}. `SECANT_LLM_PROVIDER` and `SECANT_MODEL_ID` override it. What was really used stands in every `usage.json`.",
        "- **Who decides:** the Court, in code. A model may put a name on the list of suspects. It can't convict and it can't clear.",
        f"- **Engine:** `{run['code_config_sha256']}`, Python {run['python']}, DuckDB {run['duckdb']}, {run['playbooks']} playbooks, no randomness. The mark covers code, configuration and playbooks, and stands in every package under `court.run`.",
        "- **Writes to the platform:** none. Every run ends at `pending_human_approval`.",
        "- **Read a run again:** `python -m harness.replay --trace outputs/<incident>/reasoning_trace.json`, without any model call.",
        "",
        "| Incident | Tokens | Model calls answered | Tool calls | Blocked | Seconds | Confidence |",
        "|---|--:|--:|--:|--:|--:|---|",
        *rows,
        f"| **Total** | **{tokens}** | **{answered}** | **{sum(u['total_tool_calls'] for u in used)}** | **{sum(u['blocked_tool_calls'] for u in used)}** | **{sum(u['wall_clock_seconds'] for u in used):.1f}** | |",
        "",
    ])
    Path(target).write_text(text, encoding="utf-8", newline="\n")
    return text


if __name__ == "__main__":
    main()
    print("wrote docs/usage_declaration.md")
