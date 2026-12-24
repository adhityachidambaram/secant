# Revenue mart is empty this morning

Detected: 2026-12-22 07:05 UTC by the finance team. Component: fct_revenue (BigQuery, dataset finance_mart)

## What we see
fct_revenue has 0 rows for 2026-12-21. Usually about 48,000.

## Lineage
stripe_api -> raw_payments -> stg_payments -> fct_revenue -> revenue_dashboard

## Timeline
| time (UTC) | event |
|---|---|
| 2026-12-21 14:10 | PR #812 merged: bump stripe-python from 7.9.0 to 8.0.0 |
| 2026-12-21 16:45 | PR #815 merged: add column comments to fct_revenue |
| 2026-12-22 02:00 | ingest_payments started |
| 2026-12-22 02:00 | ingest_payments failed |
| 2026-12-22 03:00 | dbt build finished, stg_payments 0 rows, fct_revenue 0 rows |

## Log of ingest_payments
```
2026-12-22 02:00:04 INFO ingest_payments start
2026-12-22 02:00:07 ERROR ingest_payments AttributeError: module 'stripe' has no attribute 'error' (stripe-python 8.0.0)
2026-12-22 02:00:07 ERROR ingest_payments task exited with return code 1
```
