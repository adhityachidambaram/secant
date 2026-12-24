"""Google Cloud's own export formats: Cloud Logging and audit entries, BigQuery jobs, and Service Health events. Each becomes one plain record."""
from __future__ import annotations

import re
from typing import Any

from . import meaning

_CODES = {1: "CANCELLED", 2: "UNKNOWN", 3: "INVALID_ARGUMENT", 4: "DEADLINE_EXCEEDED", 5: "NOT_FOUND", 6: "ALREADY_EXISTS", 7: "PERMISSION_DENIED", 8: "RESOURCE_EXHAUSTED", 9: "FAILED_PRECONDITION",
          10: "ABORTED", 13: "INTERNAL", 14: "UNAVAILABLE", 16: "UNAUTHENTICATED"}
_OWNERS = ("task-id", "task_id", "step_id", "job_name", "function_name", "service_name", "module_id", "table_id", "topic_id", "subscription_id", "bucket_name", "workflow", "cluster_name", "dataset_id")
_QUIET = {"@type", "type", "etag", "update_mask", "version", "name", "resource", "kind"}


def plain(value: dict[str, Any]) -> tuple[str, dict[str, Any]] | None:
    """(what the record is, its fields), or None when this is no Google Cloud export."""
    if "logName" in value and any(k in value for k in ("protoPayload", "textPayload", "jsonPayload")):
        return _entry(value)
    if "job_id" in value and any(k in value for k in ("statement_type", "job_type", "destination_table", "referenced_tables")):
        return "runs", _job(value)
    if "eventImpacts" in value or value.get("category") == "SERVICE_INCIDENT":
        return "service_health", _event(value)
    return None


def _entry(e: dict) -> tuple[str, dict]:
    resource, labels = e.get("resource") or {}, e.get("labels") or {}
    about = {**(resource.get("labels") or {}), **labels}
    out = dict(timestamp=e.get("timestamp") or e.get("receiveTimestamp"), severity=e.get("severity", "DEFAULT"), region=about.get("location") or about.get("region") or about.get("zone"),
               environment=about.get("environment_name"))
    owner = next((about[k] for k in _OWNERS if about.get(k)), "")
    call = e.get("protoPayload")
    if call is None:
        said = e.get("textPayload") or e["jsonPayload"].get("message") or e["jsonPayload"].get("msg") or "; ".join(f"{k}: {v}" for k, v in _leaves(e["jsonPayload"]))
        return "log", dict(out, task=owner, message=str(said))
    if done := _job_of(call):
        return "runs", _job({**done, "creation_time": out["timestamp"]})
    method, name = str(call.get("methodName", "")), _short(str(call.get("resourceName", ""))) or owner
    status = call.get("status") or {}
    if status.get("code") or meaning.level(e.get("severity")) == "ERROR":
        said = f"{_CODES.get(status.get('code'), status.get('code') or 'error')}: {status.get('message') or 'refused'} ({method} on {name})"
        return "log", dict(out, severity="ERROR", task=_owner_label(labels) or name, message=said, service_account=(call.get("authenticationInfo") or {}).get("principalEmail"))
    if not meaning.writes(method):
        return "log", dict(out, severity="INFO", task=name, message=f"{method} on {name}")
    who, details = (call.get("authenticationInfo") or {}).get("principalEmail"), _what(call)
    return "changes", dict(change_id=e.get("insertId"), timestamp=out["timestamp"], changed_by=who, target=name, type="permission" if "iam" in method.lower() else "", summary=f"{_words(method)} on {name}{': ' if details else ''}{details}",
                           affects=_members(call), environment=name if "/environments/" in str(call.get("resourceName", "")) else None)


def _owner_label(labels: dict) -> str:
    return str(labels.get("task-id") or labels.get("task_id") or "")


def _job_of(call: dict) -> dict | None:
    """The BigQuery job inside an audit entry, in its old and its new form, when it says how the job ended."""
    old = (((call.get("serviceData") or {}).get("jobCompletedEvent") or {}).get("job")) or {}
    new = (((call.get("metadata") or {}).get("jobChange") or {}).get("job")) or {}
    job = new or old
    status = job.get("jobStatus") or {}
    if not status:
        return None
    query = (job.get("jobConfig") or {}).get("queryConfig") or (job.get("jobConfiguration") or {}).get("query") or {}
    stats, table = job.get("jobStats") or job.get("jobStatistics") or {}, query.get("destinationTable")
    return dict(job_id=_short(str(job.get("jobName") or "")), destination_table=table, query=query.get("query"), state=status.get("jobState") or status.get("state"), start_time=stats.get("startTime"), end_time=stats.get("endTime"),
                error_result=status.get("errorResult") or status.get("error"), referenced_tables=stats.get("referencedTables") or (stats.get("queryStats") or {}).get("referencedTables") or [], labels=(job.get("jobConfig") or {}).get("labels"),
                user_email=(call.get("authenticationInfo") or {}).get("principalEmail"))


def _job(j: dict) -> dict:
    labels = j.get("labels") or {}
    labels = {x.get("key"): x.get("value") for x in labels if isinstance(x, dict)} if isinstance(labels, list) else labels if isinstance(labels, dict) else {}
    table, problem = _table(j.get("destination_table")), j.get("error_result") or {}
    error = f"{problem.get('reason', '')}: {problem.get('message', '')}".strip(": ") if isinstance(problem, dict) else str(problem)
    task = next((v for k, v in labels.items() if k and re.search(r"task|job|model|step", str(k))), None)
    return dict(task=task or table or j["job_id"], destination_table=table if task else None, start_time=j.get("start_time") or j.get("creation_time"), end_time=j.get("end_time"), state="FAILED" if error else j.get("state", "DONE"), error=error,
                query=j.get("query"), upstream_tables=[t for x in j.get("referenced_tables") or [] if (t := _table(x))], service_account=j.get("user_email"), region=j.get("location"))


def _event(e: dict) -> dict:
    hit = [x for x in e.get("eventImpacts") or [] if isinstance(x, dict)]
    places = [str((x.get("location") or {}).get("locationName") or "") for x in hit]
    products = [str((x.get("product") or {}).get("productName") or "") for x in hit]
    return dict(event_id=_short(str(e.get("name") or "")) or None, start_time=e.get("startTime") or e.get("begin"), end_time=e.get("endTime") or e.get("end"), region=next(filter(None, places), ""), service=next(filter(None, products), "Google Cloud"),
                message=". ".join(filter(None, [str(e.get("title") or ""), str(e.get("description") or "")])))


def _table(t: Any) -> str | None:
    """Tables arrive as {projectId, datasetId, tableId} or as projects/p/datasets/d/tables/t."""
    if isinstance(t, dict):
        found = {meaning.spelled(k): v for k, v in t.items()}
        return ".".join(str(found[k]) for k in ("dataset_id", "table_id") if found.get(k)) or None
    if isinstance(t, str) and (m := re.search(r"datasets/([^/]+)/tables/([^/]+)", t)):
        return f"{m.group(1)}.{m.group(2)}"
    return t if isinstance(t, str) else None


def _what(call: dict) -> str:
    """What an administrative call changed: roles given or taken, or the settings it carried."""
    deltas = [d for part in (call.get("serviceData"), call.get("metadata")) for d in ((part or {}).get("policyDelta") or {}).get("bindingDeltas", [])]
    if deltas:
        return "; ".join(f"{'removed' if str(d.get('action')).upper() == 'REMOVE' else 'added'} role {str(d.get('role', '')).removeprefix('roles/')} {'from' if str(d.get('action')).upper() == 'REMOVE' else 'for'} {d.get('member', '')}" for d in deltas)
    return "; ".join(f"{k} = {v}" for k, v in _leaves(call.get("request") or {}))[:500]


def _members(call: dict) -> list[str]:
    found = re.findall(r"serviceAccount:([\w.\-]+@[\w.\-]+)", str(call.get("serviceData") or call.get("metadata") or ""))
    return list(dict.fromkeys(found))


def _leaves(value: Any, name: str = "") -> list[tuple[str, Any]]:
    if isinstance(value, dict):
        return [x for k, v in value.items() if meaning.spelled(k) not in _QUIET for x in _leaves(v, f"{name}.{k}" if name else str(k))] if meaning.spelled(name) not in _QUIET else []
    if isinstance(value, list):
        return [(name, ", ".join(map(str, value)))] if value and not any(isinstance(x, (dict, list)) for x in value) else [x for v in value for x in _leaves(v, name)]
    return [(name, value)] if value not in (None, "") and meaning.spelled(name) not in _QUIET else []


def _short(resource: str) -> str:
    return resource.rstrip("/").rpartition("/")[2]


def _words(method: str) -> str:
    return meaning.spelled(re.split(r"[./]", method)[-1]).replace("_", " ")
