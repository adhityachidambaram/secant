# Phase 9: research acquisition cycles (partly running: finding candidates only)

- The acquisition scripts already exist and run by hand: `SECANT_RESEARCH/acquisition_scripts/` (`fetch.py` with retries, checksums and a resumable manifest; `get_datasets.py`, `get_papers.py`, `get_postmortems.py`, `get_status_feeds.py`, `inspect_repositories.py`).
- What is missing is the cycle: running them on a schedule and turning what they find into tests, never into silent changes.
- Running since 27 December 2026: a daily scheduled task, set up from the main chat, at 5:09 PM IST. It finds public incidents, datasets, papers and projects and notes them as candidates in the project's memory (`secant-research.md`). It downloads nothing, registers nothing and changes no code.
- Still done by hand: the downloads, checksums, licence checks and registration below (steps 1 to 3), and turning a candidate into a test (step 4).

## One cycle
1. Fetch new records only:
   - status feeds and public postmortems since the last cycle
   - paper records listed in `metadata/picked_papers.txt`
   - dataset records with a stated licence
   - Every download goes through `fetch.py`: checksum, manifest row, resumable. An answer that asks for a sign-in, a licence click or a payment is recorded as refused and never worked around.
2. Check each item:
   - the licence allows research use
   - the checksum matches the one the source publishes
   - it has not been fetched before (by checksum)
   - `validation_scripts/validate.py` passes
3. Register it in `dataset_inventory.csv`, `source_references.json` and `dataset_provenance.json`.
4. Turn new incidents into candidate test cases, not training data:
   - a postmortem with a named cause becomes a row of `master_incident_catalog.csv`
   - a dataset with labelled causes goes to a new frozen test, written down before it is opened
5. Report: what was fetched, refused, rejected and registered, with counts. Change no weight and no code.

## What learning may do with it
- New data reaches the learned weights only through `SECANT_RESEARCH/benchmarking/promote.py`: a candidate is trained, judged on recordings that no step of its training read, and promoted only if no group gets worse; the champion is kept for rollback.

## Limits on this cloud computer
- zenodo.org and huggingface.co are refused by its network settings, so RCAEval, OpenStack-RCA-Bench and MSDS cannot be fetched here. A cycle run here records them as refused.
- Nothing from a fetched file is run or installed.

## Not done
- The full cycle (fetch, check, register, turn into tests) has not been scheduled or run; only the search for candidates runs on its schedule. Phase 9 is not complete.
