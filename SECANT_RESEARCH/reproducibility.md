# How to do it again

Python 3.13 with the packages of the project, plus `pandas`, `pyarrow`, `scikit-learn`, `beautifulsoup4`, `lxml`, `httpx` and `psutil`. All commands start in the folder above this one.

| Step | Command | Time here |
|---|---|---|
| Status feeds and postmortem pages | `python SECANT_RESEARCH/acquisition_scripts/get_status_feeds.py`, then `get_postmortems.py` | minutes, needs the internet |
| Repositories, papers, datasets | `inspect_repositories.py`, `get_papers.py`, `get_datasets.py` in the same folder | minutes to an hour, needs the internet |
| Incident records | `python SECANT_RESEARCH/extraction_scripts/build_incidents.py` | seconds |
| Paper list | `python SECANT_RESEARCH/extraction_scripts/build_papers.py` | seconds |
| Dataset inventory | `python -I SECANT_RESEARCH/extraction_scripts/read_datasets.py` | under a minute |
| Testbed | `python SECANT_RESEARCH/reconstructed_incidents/testbed/run.py --seeds 1,2,3 --together 6` | about ten minutes |
| Small systems drawn at random | `python SECANT_RESEARCH/reconstructed_incidents/testbed/many.py --seeds 1-396 --together 6`, then `1000-1151` and `2000-2137` | 7 seconds for each system |
| Logs of OpenStack-RCA-Bench and MSDS, cut into failures | `python -I SECANT_RESEARCH/extraction_scripts/logs_with_causes.py learn`, then `test` | under a minute |
| Training and its test | `python SECANT_RESEARCH/benchmarking/train_ranker.py look`, `train`, `look --final`, `test` | about ten minutes |
| The quiet signs | `python SECANT_RESEARCH/benchmarking/train_ranker.py look --part own --signs <file>`, then `train_quiet_signs.py --own <file> --outside <files of signs> --out <file>` | about a minute |
| The eighth test | `many.py --seeds 8000-8139 --together 6`, then `python SECANT_RESEARCH/benchmarking/third_test.py product --code . --test eighth --out <file>`, and again with `--no-alert` | 16 minutes to record, under a minute to score |
| RCAEval, a whole system left out at a time | `python SECANT_RESEARCH/benchmarking/left_out_by_system.py <files of signs>` | seconds |
| Reading of log lines | `python SECANT_RESEARCH/benchmarking/log_reading.py learn`, then `test` | minutes |
| Variations | `python SECANT_RESEARCH/synthetic_scenarios/vary.py` | seconds |
| Data-path incidents | `python -m bench.suite build --out <folder> --seed 20261226 --n 1` | minutes |
| Lists of scenarios | `python SECANT_RESEARCH/extraction_scripts/build_manifests.py --data-path <folder>` | seconds |
| Scores | the scripts in `SECANT_RESEARCH/benchmarking/`, and `python -m bench.suite score --incidents <folder> --out <file> --final` | minutes |
| Checks | `python SECANT_RESEARCH/validation_scripts/validate.py` | under a minute |

## What comes out the same and what does not

- **The same every time:** records, lists, variations, data-path incidents and scores, given the same files and seeds.
- **Close, not the same:** testbed runs. The seed fixes the fault settings and the order of requests, but the readings are measured on a real machine. The runs that were scored are kept in `reconstructed_incidents/runs/` with checksums.
- **May change or vanish:** pages on the internet. The manifest holds the checksum of what was read. A later copy with another checksum is another text.

## What is not in the repository

Raw pages, feeds, code of others, datasets and abstracts of papers. They belong to others. `download_manifest.csv` holds address, checksum and licence of each, and the scripts fetch them again.

## If a download is refused

The manifest gives the reason. Data behind a registration has to be requested on the official page named in `dataset_inventory.csv`. No script here works around a login or a licence.
