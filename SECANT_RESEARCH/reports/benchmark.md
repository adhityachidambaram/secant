# Secant benchmark report (Phase 11, 27 December 2026)

- Every figure here was measured, and each says on what. Most tests are recordings of systems we built (the testbed), so judges' bundles may score lower.
- "Opened once" means the test's kinds were written down and the code frozen before it was recorded, and it was scored once. A test that has been opened is not used again to judge a change.

## 1. Data incidents (the original Secant path)
Measured on the laptop at commit 5b68828 (`SECANT_RESEARCH/reports/data_path_scores.json`), 293 cases.
| Measure | Result |
|---|---|
| Right cause | 255 of 293 (87%) |
| Settled with certainty, and right | 138 of 138 (0 certain and wrong) |
| Innocent change blamed / true cause cleared | 0 / 0 |
| False alarms seen through | 12 of 12 |
| Claims with valid evidence | 556 of 556 |
| Secrets leaked | 0 |
| Seconds per case (median, slowest) | 0.82, 9.7 |

## 2. Public service-failure data (RCAEval, blind)
Measured on the laptop at 5b68828 (`service_faults_blind.json`, `rcaeval_by_system.json`). The data can't be downloaded here, so these were not re-run.
| Measure | Secant | BARO (published method) | Chance |
|---|---|---|---|
| Right service first, 270 cases | 78% (95%: 73 to 83%) | 36% | 5% |
| Right service in the first 3 / 5 | 87% / 94% | 89% / 93% | – |

By what the bundle holds (right service first):
| Modality | Cases | Right | Certain, and right |
|---|---|---|---|
| Readings only | 735 | 687 (93%) | 12 of 14 |
| Logs only | 269 | 262 (97%) | 95 of 96 |
| Readings, logs and requests | 60 | 60 | 59 of 59 |

By fault class (270 blind cases): resource faults Secant alone got 68, BARO alone 0; network 33 to 1; code 31 to 16.

## 3. Detection: finding when a service system went wrong (Phase 3)
`detect_services.py`, by-measure detector, limits learned on healthy learning recordings (at most 1 in 20 healthy with an alarm).
| Recordings | Faults found | Healthy with an alarm | Alarm before the fault | F1 | Median delay |
|---|---|---|---|---|---|
| Learning (limits set here) | 444 of 466 | 4 of 82 | 4 | 0.967 | 2 s |
| Second test | 113 of 126 | 0 of 12 | 1 | 0.942 | 2 s |
| Third test | 104 of 112 | 1 of 14 | 3 | 0.945 | 2 s |
| Fourth test (opened once) | 75 of 91 | 0 of 14 | 2 | 0.893 | 2 s |
| Fifth and sixth tests together | 152 of 196 | 0 of 49 | 3 | 0.866 | 2 s |

- Eight other detectors were compared on the same recordings (`detection_services.json`); the by-measure detector had the best F1 on learning.
- Brand-new kinds move readings less, so recall falls on later tests; healthy systems still raise no alarm.

## 4. Diagnosis of service failures on tests opened once (the testbed, whole product)
Raw bundle (OpenTelemetry spans, Prometheus readings, logs, Alertmanager webhook) → `read_any` → `investigate`. "Certain" is a likely cause at confidence 0.55 or more.

With the alert:
| Test | Known kinds right | Brand-new kinds right | Healthy named | Certain and wrong |
|---|---|---|---|---|
| Third (126 systems) | 54 of 56 | 24 of 28 | 0 of 14 | 1 |
| Fourth (105) | 52 of 56 | 10 of 28 | 0 of 14 | 1 of 54 certain |
| Fifth (105) | 54 of 56 | 17 of 28 | 0 of 21 | 4 of 61 certain |
| Sixth (140) | 54 of 56 | 11 of 28 | 1 of 28 | 1 of 60 certain |
| Seventh (140) | 54 of 56 | 20 of 28 | 3 of 28 | 2 of 62 certain |
| Eighth (140), with the quiet signs | 56 of 56 | 25 of 28 | 2 of 28 | 0 of 74 certain |

Without any alert (the moment found by the Phase 3 detector):
| Test | Known kinds right | Brand-new kinds right | Healthy named |
|---|---|---|---|
| Fourth | 53 of 56 | 4 of 28 | 0 of 14 |
| Fifth | 53 of 56 | 12 of 28 | 0 of 21 |
| Sixth | 52 of 56 | 10 of 28 | 0 of 28 |
| Seventh | 51 of 56 | 17 of 28 | 0 of 28 |
| Eighth, with the quiet signs | 52 of 56 | 22 of 28 | 0 of 28 |

- Up to the seventh test the rows show the version without the quiet signs. On the eighth test that version had 22 of 28 brand-new kinds right with the alert and 15 of 28 without, against 25 of 28 and 22 of 28 with them.
- Brand-new kinds swing from test to test, depending on whether the fault moves a reading at the faulty service itself.
- When Secant is unsure it names nothing rather than something wrong: most misses on brand-new kinds are "nothing named".
- The cloud session's three tests (140 systems each, `cloud_seventh_test.md` to `cloud_ninth_test.md`) were scored again on this main (`cloud_tests_on_main.md`). Main alone: 56 of 56 known kinds on each with the alert, brand-new kinds 20, 27 and 26 of 28. One change from them is added: a service that alone asks a callee again after a good answer is named, never certain. Over these ten runs it gets 24 more `cache_stampede` systems right (main alone: 1 of 70) and makes no answer worse; 9 of the 24 are on this machine's seventh and eighth tests, which it never saw.

By brand-new kind, with the alert (right of 7):
| Test | Kinds |
|---|---|
| Fourth | `creeping_delay` 7, `gc_pauses` 3, `fan_out` 0, `connection_churn` 0 |
| Fifth | `warm_up` 7, `slow_lookup` 7, `bad_rows` 2 (5 named wrong), `thread_leak` 1 |
| Sixth | `cpu_steal` 7, `tail_spikes` 4, `pool_shrink` 0, `log_spam` 0 |
| Seventh | `poison_item` 6, `memory_spike` 7, `disk_slow` 7, `cache_stampede` 0 |
| Eighth, with the quiet signs | `slow_replica` 7, `growing_scan` 7, `deadlocks` 7, `cut_answers` 4 |

## 5. Calibration (Part L)
`calibration.py`: how well the belief in the first service matches how often it is right.
| Recordings | Cases | Right | Brier | ECE | Certain, and right |
|---|---|---|---|---|---|
| Learning (fitted here) | 426 | 413 | 0.025 | 0.020 | 367 of 367 |
| Second test | 113 | 99 | 0.095 | 0.103 | 82 of 87 |
| Third test | 93 | 85 | 0.069 | 0.055 | 68 of 69 |

## 6. The investigation around the answer (Phases 4 to 6, fifth test, 84 faults)
| Measure | Result |
|---|---|
| Faulty service among the services weighed | 79 of 84 |
| Causal-chain links that are real calls | 202 of 367 (192 before the chain followed the calls) |
| Dependency map recall / precision | 1.00 / 0.94 |

## 7. Cost (Phase 8)
One investigation, each in a fresh process (`cost.py`, 55 learning recordings, one in ten):
| Measure | Median | 95th percentile | Worst |
|---|---|---|---|
| Bundle size | 362 KB | – | 585 KB |
| Seconds to read the bundle | 0.047 | 0.059 | 0.063 |
| Seconds to investigate | 0.051 | 0.110 | 0.141 |
| Peak memory | 69 MB | 80 MB | 80 MB |

Large inputs (Phase 2, `ingestion.json`):
| Input | Seconds | Peak memory |
|---|---|---|
| 160 recordings in one tgz (757,299 records) | 4.3 | 505 MB |
| OpenTelemetry file, 49.5 MB | 1.3 | 447 MB |
| Prometheus file, 47.7 MB | 3.1 | 375 MB |
| Span file of 1.1 GB, read as a stream | 13.1 | 354 MB (all 41 requests of the faulty recording kept) |

Every format (OpenTelemetry, Jaeger, Zipkin) gave the engine the same input for 686 of 686 recordings.

## 8. Limits found
- A service that opens a new connection for every call (`connection_churn`) moves no reading a bundle holds (cpu, memory, errors, latency, workload, connections, pool), and its requests take as long as before on the testbed. Secant names it right in 0 of 7 on the fourth test and 1 of 28 over the cloud eighth and ninth tests, with and without an alert. A bundle with a count of connections opened per second would be needed; none of ours has one.

## 9. What is not measured
- Judges' own bundles, and real production systems beyond the public datasets above.
- RCAEval and the other public datasets could not be downloaded here, so sections 1 and 2 were not re-run after Phase 2.
- Retraining the learned signs with the outside data: not done here.
