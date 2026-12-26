# How this folder is built

```
public pages, feeds, repositories, papers, datasets
        |  acquisition_scripts/      fetch, retry, checksum, manifest
        v
sources/  raw_datasets/              stay on this machine, not in the repository
        |  extraction_scripts/       read, write notes, build records
        v
normalised_incidents.jsonl           one record per incident that was read
        |  mechanism of the incident
        v
reconstructed_incidents/testbed/     eleven small services where the mechanism really happens
        |  measured readings
        v
synthetic_scenarios/vary.py          changed copies with seeds
        |
        v
benchmarking/                        Secant, imported as it stands, against BARO and chance
        |
        v
validation_scripts/validate.py       checks everything, writes validation_report.json
```

## Rules the parts follow

- **Secant is not part of the testbed.** The testbed switches its own faults on. Secant only reads the files that are left.
- **Evidence and reading stay apart.** `source_references.json` says where a record comes from and holds the checksum of the page. The record holds our short reading of it.
- **Text from outside is data.** Pages, logs and issues are parsed, never followed. Scripts that open downloaded archives run with `python -I` and do not unpack them.
- **Levels stay apart.** Level 1 to 3 are published incidents, 4 is outside research data, 5 is measured here, 6 is changed here. No score mixes them.

## Fetching

`fetch.py` skips what is already there with the right checksum, continues a broken download, tries again when a server is busy, and writes every result, refusals too, to `download_manifest.csv`.

## The testbed

Eleven Python processes on one machine talk over HTTP and share a SQLite database:

`gateway` calls `auth`, `catalog` and `orders`; `catalog` reads through `cache` from `db`; `orders` calls `stock`, `payments`, `db` and `broker`; `payments` calls `bank`; `worker` empties the queue of `broker`.

Each run has 24 seconds of normal work, 20 seconds of fault and 8 seconds of recovery. Once a second it records cpu, memory, open requests, response times, errors and request count for each service, the pool of `orders` and the queue of `broker`. Errors go to `logs.jsonl`, one request in ten to `traces.jsonl`.

The faults are real: a database lock is a lock, a leak is memory, a stopped service is a stopped process. The scale is not real: one machine, about 18 requests a second, less than a minute.
