from __future__ import annotations

from typing import Any

from schemas.incident_bundle import IncidentBundle


def get_logs(bundle: IncidentBundle, component: str | None = None, limit: int = 50) -> dict[str, Any]:
    """Fetch read-only log entries for a component from the incident bundle."""
    logs = bundle.fixtures.get("logs", [])
    if component:
        logs = [entry for entry in logs if entry.get("component") == component]
    return {"component": component, "entries": logs[:limit]}


def get_metrics(bundle: IncidentBundle, component: str | None = None) -> dict[str, Any]:
    """Fetch read-only time-series or summary metrics for a component."""
    metrics = bundle.fixtures.get("metrics", {})
    if component and isinstance(metrics, dict):
        return {"component": component, "metrics": metrics.get(component, {})}
    return {"component": component, "metrics": metrics}


def get_metadata(bundle: IncidentBundle, entity_id: str | None = None) -> dict[str, Any]:
    """Fetch read-only execution metadata and schema fingerprints."""
    metadata = bundle.fixtures.get("metadata", {})
    if entity_id and isinstance(metadata, dict):
        return {"entity_id": entity_id, "metadata": metadata.get(entity_id, {})}
    return {"entity_id": entity_id, "metadata": metadata}


def read_config(bundle: IncidentBundle, component: str | None = None) -> dict[str, Any]:
    """Read configuration snapshots for a component without mutating state."""
    configs = bundle.fixtures.get("config", {})
    if component and isinstance(configs, dict):
        return {"component": component, "config": configs.get(component, {})}
    return {"component": component, "config": configs}


def fetch_git_diffs(bundle: IncidentBundle, repo: str | None = None) -> dict[str, Any]:
    """Fetch recent read-only git commits and diffs from the incident bundle."""
    diffs = bundle.fixtures.get("git_diffs", [])
    if repo:
        diffs = [d for d in diffs if d.get("repo") == repo]
    return {"repo": repo, "diffs": diffs}


def search_incidents(bundle: IncidentBundle, query: str = "") -> dict[str, Any]:
    """Search past incident records matching a query string."""
    incidents = bundle.fixtures.get("past_incidents", [])
    if query:
        q = query.lower()
        incidents = [i for i in incidents if q in str(i).lower()]
    return {"query": query, "incidents": incidents}


def get_lineage(bundle: IncidentBundle, target_node: str | None = None) -> dict[str, Any]:
    """Inspect upstream DAG lineage and compute the Earliest Divergent Node (EDN)."""
    start = target_node or bundle.signal.component
    node_map = {n.node_id: n for n in bundle.lineage_nodes}
    upstream_adj: dict[str, list[str]] = {}
    for edge in bundle.lineage_edges:
        upstream_adj.setdefault(edge.downstream_id, []).append(edge.upstream_id)

    visited: list[str] = []
    queue: list[str] = [start]
    seen: set[str] = {start}
    divergent_nodes: list[str] = []
    nodes: list[dict[str, Any]] = []

    while queue:
        curr = queue.pop(0)
        visited.append(curr)
        node = node_map.get(curr)
        if node is not None:
            comparable = node.schema_fingerprint is not None and node.prior_healthy_fingerprint is not None
            schema_drifted = comparable and node.schema_fingerprint != node.prior_healthy_fingerprint
            nodes.append({"id": curr, "status": node.status, "schema_changed": schema_drifted if comparable else None})
            if node.status in ("FAILED", "DEGRADED") or schema_drifted:
                divergent_nodes.append(curr)
        for up in upstream_adj.get(curr, []):
            if up not in seen:
                seen.add(up)
                queue.append(up)

    edn = divergent_nodes[-1] if divergent_nodes else None
    return {
        "target_node": start,
        "inspected_nodes": visited,
        "nodes": nodes,
        "divergent_nodes": divergent_nodes,
        "earliest_divergent_node": edn,
    }


def read_source_data(bundle: IncidentBundle, table: str | None = None, limit: int = 20) -> dict[str, Any]:
    """Read a bounded sample of source data rows for quality inspection."""
    rows = bundle.fixtures.get("source_data", {})
    if table and isinstance(rows, dict):
        return {"table": table, "rows": rows.get(table, [])[:limit]}
    return {"table": table, "rows": rows}


CONNECTOR_REGISTRY = {
    "get_logs": get_logs,
    "get_metrics": get_metrics,
    "get_metadata": get_metadata,
    "read_config": read_config,
    "fetch_git_diffs": fetch_git_diffs,
    "search_incidents": search_incidents,
    "get_lineage": get_lineage,
    "read_source_data": read_source_data,
}
