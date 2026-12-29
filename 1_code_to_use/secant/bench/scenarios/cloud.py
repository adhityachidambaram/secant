"""Incidents on Google Cloud, written in the formats its own tools export: Cloud Logging and audit entries, BigQuery jobs, Airflow task instances from Composer,
Cloud Monitoring incidents and Service Health events. Every name, time and wording varies with the seed; the answer is only in the key."""
from __future__ import annotations

import json
import random
from datetime import datetime, timedelta
from pathlib import Path

DAY = "2026-12-21"
_WORDS = ["orders", "shipments", "payments", "refunds", "stores", "drivers", "claims", "tariffs", "parcels", "invoices", "returns", "routes", "stock", "leads", "visits", "customers"]
_REGIONS = ["us-central1", "europe-west1", "asia-south1", "europe-west4", "us-east4"]
_ORGS = ["northwind", "bluefin", "marigold", "tundra", "juniper", "saffron"]
FAMILIES = ["iam_removed", "iam_wrong_scope", "bigquery_quota", "bigquery_rate_limit", "composer_memory", "composer_dependency", "region_outage", "region_outage_unannounced"]


class Export:
    """Collects what the tools of one project would hand over."""

    def __init__(self, seed: int) -> None:
        self.rng = r = random.Random(seed)
        self.project, self.region, self.other = f"{r.choice(_ORGS)}-data-{r.choice(['prod', 'prd', 'live'])}", *r.sample(_REGIONS, 2)
        self.dag, self.environment = f"{r.choice(['daily', 'nightly', 'morning'])}_{r.choice(['finance', 'sales', 'ops'])}", f"composer-{r.choice(['main', 'prod', 'etl'])}"
        self.account = f"{r.choice(['etl', 'composer', 'loader', 'dataflow'])}-{r.randint(10, 99)}@{self.project}.iam.gserviceaccount.com"
        self.dataset, topics = r.choice(["analytics", "reporting", "mart"]), r.sample(_WORDS, 4)
        self.loads, self.build, self.report = [f"load_{t}" for t in topics], f"build_{r.choice(['revenue', 'margin', 'summary'])}_{r.randint(1, 9)}", f"{r.choice(['revenue', 'margin', 'kpi'])}_daily"
        self.topics, self.log, self.tasks, self.jobs, self.health = topics, [], [], [], []
        self.buckets = {t: f"{self.project}-{t}-{r.choice(['landing', 'inbox', 'raw'])}" for t in topics}
        self.where = dict.fromkeys(self.loads + [self.build], self.region)
        for back in range(4, 0, -1):
            self.day(str(datetime.fromisoformat(DAY).date() - timedelta(days=back)), {})

    def entry(self, ts: str, kind: str, about: dict, severity: str, **payload) -> None:
        self.log.append(dict(insertId=f"{self.rng.getrandbits(48):x}", logName=f"projects/{self.project}/logs/{payload.pop('log', 'airflow-worker')}", receiveTimestamp=f"{ts}.412Z", resource=dict(type=kind, labels=dict(project_id=self.project, **about)), severity=severity, timestamp=f"{ts}.118Z", **payload))

    def said(self, ts: str, task: str, text: str, severity: str = "INFO") -> None:
        self.entry(ts, "cloud_composer_environment", dict(environment_name=self.environment, location=self.where[task]), severity, textPayload=text, labels={"workflow": self.dag, "task-id": task, "try-number": "1"})

    def audit(self, ts: str, method: str, resource: str, service: str, kind: str, about: dict, **call) -> str:
        self.entry(ts, kind, about, "NOTICE", log="cloudaudit.googleapis.com%2Factivity", protoPayload={"@type": "type.googleapis.com/google.cloud.audit.AuditLog", "authenticationInfo": {"principalEmail": f"{self.rng.choice(['platform', 'dba', 'release', 'ops'])}@{self.project.split('-')[0]}.example"},
                   "authorizationInfo": [{"granted": True, "permission": method, "resource": resource}], "methodName": method, "resourceName": resource, "serviceName": service, "status": {}, **call})
        return f"change:{self.log[-1]['insertId']}"

    def day(self, day: str, errors: dict[str, str]) -> None:
        """One night: the loads, then the build. A task that fails takes the build with it."""
        minute = self.rng.randint(2, 9)
        for i, task in enumerate(self.loads):
            self._task(day, task, f"01:{minute + 4 * i:02d}", errors.get(task))
        down = [t for t in self.loads if t in errors]
        self._task(day, self.build, f"02:{minute:02d}", errors.get(self.build), waits=bool(down))

    def _task(self, day: str, task: str, at: str, error: str | None, waits: bool = False) -> None:
        start, end = f"{day}T{at}:00", f"{day}T{at[:3]}{int(at[3:]) + 2:02d}:40"
        self.tasks.append(dict(dag_id=self.dag, task_id=task, execution_date=f"{day}T00:30:00+00:00", start_date=None if waits else f"{start}+00:00", end_date=f"{end}+00:00", state="upstream_failed" if waits else "failed" if error else "success", try_number=0 if waits else 3 if error else 1, operator="PythonOperator"))
        if waits:
            return
        self.said(start, task, f"Starting attempt 1 of 3 for {day}")
        if error:
            self.said(end, task, error, "ERROR")
        else:
            self.said(end, task, f"Marking task as SUCCESS. dag_id={self.dag}, task_id={task}")
        name = task.removeprefix("load_") if task != self.build else self.report
        table = lambda t: dict(project_id=self.project, dataset_id=self.dataset, table_id=t)
        reads = [table(t) for t in self.topics] if task == self.build else []
        problem = None if not error else dict(reason=error.split(":")[0] if ":" in error else "internalError", message=error)
        self.jobs.append(dict(creation_time=f"{start.replace('T', ' ')} UTC", project_id=self.project, user_email=self.account, job_id=f"airflow_{self.dag}_{task}_{day.replace('-', '')}", job_type="QUERY" if reads else "LOAD", location=self.where[task], start_time=f"{start.replace('T', ' ')} UTC",
                              end_time=f"{end.replace('T', ' ')} UTC", state="DONE", error_result=problem, destination_table=table(name), referenced_tables=reads, labels=[dict(key="airflow-task-id", value=task)]))

    def bystanders(self) -> list[str]:
        """Changes of the same night that have nothing to do with it."""
        r, quiet = self.rng, self.rng.choice(self.topics)
        first = self.audit(f"2026-12-20T{r.randint(9, 12)}:14:09", "google.cloud.bigquery.v2.TableService.PatchTable", f"projects/{self.project}/datasets/{self.dataset}/tables/{quiet}", "bigquery.googleapis.com", "bigquery_dataset", dict(dataset_id=self.dataset),
                           request=dict(table=dict(description=r.choice(["Owned by the finance desk", "One row per event", "See the data catalogue"]))))
        self.audit(f"2026-12-20T{r.randint(13, 15)}:31:44", "google.iam.admin.v1.GetServiceAccount", f"projects/-/serviceAccounts/{self.account}", "iam.googleapis.com", "service_account", dict(email_id=self.account))
        second = self.audit(f"2026-12-20T{r.randint(16, 17)}:05:20", "storage.setIamPermissions", f"projects/_/buckets/{self.project}-exports", "storage.googleapis.com", "gcs_bucket", dict(bucket_name=f"{self.project}-exports", location=self.region),
                            serviceData=dict(policyDelta=dict(bindingDeltas=[dict(action="ADD", member=f"group:analysts@{self.project.split('-')[0]}.example", role="roles/storage.objectViewer")])))
        return [first, second]

    def write(self, out: Path, summary: str) -> None:
        files = dict(cloud_logging=sorted(self.log, key=lambda e: e["timestamp"]), airflow_task_instances=dict(task_instances=self.tasks, total_entries=len(self.tasks)), bigquery_jobs=self.jobs,
                     airflow_tasks=dict(tasks=[dict(task_id=t, downstream_task_ids=[self.build]) for t in self.loads] + [dict(task_id=self.build, downstream_task_ids=[])]),
                     monitoring_incident=dict(version="1.2", incident=dict(incident_id=f"0.{self.rng.getrandbits(32):x}", scoping_project_id=self.project, started_at=int(datetime.fromisoformat(f"{DAY}T04:20:00+00:00").timestamp()), ended_at=None, state="open", summary=summary,
                                              policy_name=f"{self.report} freshness", condition_name="No rows written today", resource=dict(type="bigquery_table", labels=dict(dataset_id=self.dataset, table_id=self.report)))))
        if self.health:
            files["service_health"] = dict(events=self.health)
        out.mkdir(parents=True, exist_ok=True)
        for name, value in files.items():
            (out / f"{name}.json").write_text(json.dumps(value, indent=1), encoding="utf-8", newline="\n")


def build(out: Path, seed: int, case: str) -> dict:
    x = Export(seed)
    r, victim = x.rng, x.rng.randrange(4)
    topic, load = x.topics[victim], x.loads[victim]
    bucket, at, decoys = x.buckets[topic], f"2026-12-20T{r.randint(18, 22)}:{r.randint(10, 59)}:12", x.bystanders()
    member, cause, errors = f"serviceAccount:{x.account}", None, {}
    if case == "iam_removed":
        role = r.choice(["roles/storage.objectViewer", "roles/storage.legacyBucketReader"])
        cause = x.audit(at, "storage.setIamPermissions", f"projects/_/buckets/{bucket}", "storage.googleapis.com", "gcs_bucket", dict(bucket_name=bucket, location=x.region), serviceData=dict(policyDelta=dict(bindingDeltas=[dict(action="REMOVE", member=member, role=role)])))
        errors[load] = f"google.api_core.exceptions.Forbidden: 403 GET https://storage.googleapis.com/storage/v1/b/{bucket}/o: {x.account} does not have {r.choice(['storage.objects.list', 'storage.objects.get'])} access to the Google Cloud Storage bucket."
    elif case == "iam_wrong_scope":
        cause = x.audit(at, "SetIamPolicy", f"projects/{x.project}/datasets/{x.dataset}", "bigquery.googleapis.com", "bigquery_dataset", dict(dataset_id=x.dataset),
                        serviceData=dict(policyDelta=dict(bindingDeltas=[dict(action="REMOVE", member=member, role="roles/bigquery.dataEditor"), dict(action="ADD", member=member, role="roles/bigquery.metadataViewer")])))
        errors[x.build] = f"accessDenied: Access Denied: Table {x.project}:{x.dataset}.{r.choice(x.topics)}: User does not have permission to query table, or perhaps it does not exist."
    elif case in ("bigquery_quota", "bigquery_rate_limit"):
        setting = r.choice(["core-parallelism", "core-max_active_tasks_per_dag", "celery-worker_concurrency"])
        cause = x.audit(at, "google.cloud.orchestration.airflow.service.v1.Environments.UpdateEnvironment", f"projects/{x.project}/locations/{x.region}/environments/{x.environment}", "composer.googleapis.com", "cloud_composer_environment", dict(environment_name=x.environment, location=x.region),
                        request=dict(updateMask="config.software_config.airflow_config_overrides", environment=dict(config=dict(softwareConfig=dict(airflowConfigOverrides={setting: str(r.choice([64, 96, 128]))})))))
        text = "quotaExceeded: Quota exceeded: Your project exceeded quota for concurrent queries. For more information, see the quota documentation" if case == "bigquery_quota" else "rateLimitExceeded: Exceeded rate limits: too many table update operations for this table"
        errors = {t: text for t in r.sample(x.loads, 3)}
    elif case == "composer_memory":
        cause = x.audit(at, "google.cloud.orchestration.airflow.service.v1.Environments.UpdateEnvironment", f"projects/{x.project}/locations/{x.region}/environments/{x.environment}", "composer.googleapis.com", "cloud_composer_environment", dict(environment_name=x.environment, location=x.region),
                        request=dict(updateMask="config.workloads_config.worker", environment=dict(config=dict(workloadsConfig=dict(worker=dict(cpu=1, memoryGb=r.choice([1, 2]), maxCount=3))))))
        errors[x.build] = r.choice(["Task exited with return code Negsignal.SIGKILL. The worker ran out of memory", "airflow.exceptions.AirflowException: Worker pod evicted: The node was low on resource: memory. Exit code 137"])
    elif case == "composer_dependency":
        package = r.choice(["pandas", "sqlalchemy", "pyarrow"])
        cause = x.audit(at, "google.cloud.orchestration.airflow.service.v1.Environments.UpdateEnvironment", f"projects/{x.project}/locations/{x.region}/environments/{x.environment}", "composer.googleapis.com", "cloud_composer_environment", dict(environment_name=x.environment, location=x.region),
                        request=dict(updateMask="config.software_config.pypi_packages", environment=dict(config=dict(softwareConfig=dict(pypiPackages={package: f"=={r.randint(2, 4)}.0.0"})))))
        errors[load] = f"Traceback (most recent call last): ImportError: cannot import name '{r.choice(['read_gbq', 'Engine', 'Table'])}' from '{package}'"
    else:
        for t in (hit := r.sample(x.loads, 3)):
            x.where[t] = x.other
        errors = {t: r.choice([f"backendError: Error encountered during execution. Retrying may solve the problem. Location: {x.other}", f"503 The service is currently unavailable. Location: {x.other}"]) for t in hit}
        for task in x.tasks + x.jobs:
            if task.get("location") and task["job_id"].split("_20")[0].endswith(tuple(hit)):
                task["location"] = x.other
        for e in x.log:
            if (e.get("labels") or {}).get("task-id") in hit:
                e["resource"]["labels"]["location"] = x.other
        cause = f"service:{x.other}"
        if case == "region_outage":
            x.health.append(dict(name=f"projects/{x.project}/locations/global/events/{r.getrandbits(32):x}", title=f"Elevated error rates in {x.other}", description="Our engineers are investigating. Requests may fail with backend errors.", category="SERVICE_INCIDENT", state="ACTIVE", startTime=f"{DAY}T00:52:00Z", updateTime=f"{DAY}T03:10:00Z",
                                 eventImpacts=[dict(product=dict(productName="BigQuery"), location=dict(locationName=x.other))]))
    x.day(DAY, errors)
    x.write(out, f"Table {x.dataset}.{x.report} has not been updated for {r.randint(25, 29)} hours.")
    return dict(cause=cause, accept=[cause], innocent=decoys, domain=case, false_alarm=False, node=x.build)
