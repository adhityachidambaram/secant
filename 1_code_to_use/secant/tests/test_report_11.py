"""Report 11: a service's name in a heading says nothing about the kind of table. A readings file with one column for each service and measure
stays readings when a service is called "billing-job" or a measure "retries"; a narrow table whose whole headings are exit codes, attempts or job
names is still a table of job runs (desk T7)."""
from ingest.anything.assemble import _readings_shaped

T = lambda i: f"2026-01-01T00:0{i}:00Z"


def test_readings_whose_headings_hold_job_words_stay_readings():
    assert _readings_shaped([dict(time=T(i), **{"billing-job_cpu": 1, "billing-job_mem": 2, "api_cpu": 3, "batch_latency": 4}) for i in range(3)])
    assert _readings_shaped([dict(time=T(i), **{"api_retries": 1, "api_cpu": 2, "db_cpu": 3}) for i in range(3)])
    wide = {f"svc{k}_{m}": k for k in range(6) for m in ("cpu", "mem", "job")}
    assert _readings_shaped([dict(time=T(i), **wide) for i in range(3)])


def test_a_narrow_table_of_job_runs_is_not_readings():
    assert not _readings_shaped([dict(timestamp=T(i), duration_ms=5, exit_code=0) for i in range(3)])
    assert not _readings_shaped([dict(at=T(i), runtime_seconds=5, attempt=1) for i in range(3)])
    assert not _readings_shaped([dict(job="load", at=T(i), runtime_seconds=5, attempt=1) for i in range(3)])
