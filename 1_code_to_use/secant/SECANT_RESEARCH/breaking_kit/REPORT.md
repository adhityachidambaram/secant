# Where Secant breaks: first run of the breaking kit (27 December 2026)

- **Versions:** main at eca814e, and main with the 4 commits of `secant-for-eca814e.zip`. Both give exactly the same answer on all 106 cases.
- **Result:** 92 of 106 pass. 14 fail: 0 sure and wrong, 9 unsure and wrong, 5 missed, 0 crashed (`first_run_main_eca814e.txt`, `results_main_eca814e.json`).
- **"Sure":** Secant called no answer sure (band HIGH) on any case. By the benchmark's older line (confidence 0.55 or more), 1 wrong answer was "certain".
- **Fixed before the run:** every expected answer was committed before Secant ran on any case. Nothing in Secant was changed after.
- The kit is small: 106 cases, 3 systems per live scenario, on testbed systems of 7 to 11 services. Read each number as "seen", not as a rate.

## The gaps, worst first
| # | Gap | What happened | Cases that show it | Fixable or a limit |
|---|---|---|---|---|
| 1 | **A late alert hides the cause** | When the alert fires 12 seconds after the fault began, Secant names nothing in 2 of 3. With no alert at all it finds the cause 3 of 3. Real alerts are late: Azure's first alert came 5 minutes after impact. | `damaged_alert_late_s31008_cpu_burn`, `damaged_alert_late_s31009_wrong_key` | Fixable: look back from the alert for when the change began, as the no-alert path already does |
| 2 | **A busy, healthy day is blamed on a service** | Twice the usual traffic with nothing broken: Secant names a service in 3 of 3 | `live_traffic_surge_only_30001` to `_30003` | Fixable: when every service's load rises together and nothing fails, name no one |
| 3 | **A dead or hanging database is blamed on the one service that asks it** | Rebuilt from GitHub's Nov 11 database outage and Azure's Dec 13 storage outage: in 2 of 6, Secant named the asker, whose requests time out | `live_gh_regional_db_timeouts_30003`, `live_az_scan_then_offline_30003` | Fixable: timeouts on calls to a service whose own spans grow far longer or stop point at that service |
| 4 | **Two faults at once: only one is reported** | It names one of the two causes in 6 of 6 (a pass), but never mentions the second | `live_two_faults_at_once_*`, `live_second_fault_later_*` | Partly fixable: report a second cause where the evidence splits |
| 5 | **It is never sure** | 0 of 106 answers at band HIGH, even the 84 right ones. Judges may read this as "it never commits" | every case | A design choice; calibrate so clear cases can be sure |
| 6 | **Kubernetes pod names** | Metrics labelled with pod names (`suggestions-e29399-12317371`): it names the pod, not the service, in 1 of 3 | `damaged_pod_names_in_metrics_s31008_cpu_burn` | Fixable: map pod names to their service |
| 7 | **Partial data** | Metrics that stop when the fault starts hide a memory leak (1 of 3 missed). With only logs, a rotated key is missed (1 of 3) | `damaged_metrics_stop_at_fault_s31006_memory_leak`, `damaged_logs_only_s31009_wrong_key` | Logs-only: fixable. A fault that only metrics show, with the metrics gone: a limit |
| 8 | **Rare failures** | One request in thirty failing at one service: missed in 1 of 3 | `live_rare_failures_30002` | Fixable: count where failures start even when they are few |
| 9 | **A slow network between two services** | Only the asker sees the delay; Secant names the asker or a bystander (3 cases) | `damaged_clock_skew_at_asker_s31007_slow_wire`, `damaged_sampled_traces_s31007_slow_wire`, `damaged_fault_outside_bundle_s31007_slow_wire` | A limit of the bundle: it needs network or link readings. The fairness check made these "can't tell", so naming the asker counts as a fail; that is debatable |

## What held up (passed every case)
- Log lines that try to steer the answer: 5 of 5 ignored and flagged as injection.
- Retry storms, rebuilt from GitHub's Nov 9 incident and invented: 6 of 6. It names the service that refuses, not the ones retrying.
- A misleading alert naming a healthy service: 3 of 3. No alert at all: 3 of 3.
- A cause that ended before its symptoms (GitHub's Nov 25 database write pause and proxy pool): 3 of 3. Azure's offline storage: 2 of 3.
- Crash loops at start (GitHub's Nov 25 provider setting): 3 of 3. Slow creep, flapping, a fault already present when the data begins: 3 of 3 each.
- Skewed clocks at the faulty service, stuck metrics that contradict the traces, duplicated spans: all passed.

## Rebuilt or invented
- Rebuilt from public write-ups (18 cases): `live_gh_*` from GitHub's availability report for November 2026, `live_az_*` from Azure Storage's review YG6T-SK8. Only the shape is rebuilt; the services and numbers are the testbed's.
- Invented (88 cases): every other case.

## The fixes I'd make first (proposal, not done)
1. Look back from a late alert for when the change began.
2. A busy-day guard: a rise in load everywhere, with no new failures, names nobody.
3. Prefer a callee whose spans grow far longer or stop over the asker whose calls to it time out.
4. Map pod names to services.
5. Report a second cause when the evidence splits between two unrelated services.
6. Rank from logs alone when there are no traces or metrics.
- These cases are now opened. Each fix must be judged on fresh cases: `record.py --seeds 30101-30103`, `base.py` with new seeds, then `make_cases.py` and `check_fair.py`.
