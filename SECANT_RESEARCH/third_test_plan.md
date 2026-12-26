# Third final test: written before it was recorded (27 December 2026)

## What is frozen
- The code of Secant at the commit that adds this file. Its `secant_court/signs.json` is the shipped one, unchanged (sha256 below).
- Nothing in `secant_court/` or `ingest/` changes after the recording starts. A change after it opens would need a fourth test.

## Systems
- Seeds 3000 to 3125, drawn by `SECANT_RESEARCH/reconstructed_incidents/testbed/many.py`, recorded once on 27 December 2026.
- Kinds, by `seed % 18`:
  - four brand-new kinds (track C), written here before any was recorded: `hangs_some`, `big_reply`, `slow_writes`, `flapping`
  - the four kinds of the second test (`disk_full`, `one_at_a_time`, `storm`, `wrong_reply`): studied after the second test opened, so on this test they show whether the change works, and they are not new to the design
  - eight known kinds (track A): `slow`, `refuses`, `bug`, `lock`, `crashes`, `stopped`, `memory_leak`, `wrong_key`
  - healthy systems, twice in every 18 seeds
- Every system is new: names, connections, wording and load come from its seed.

## How it is scored
- The whole product: each recording as a raw bundle (OTLP traces, a Prometheus scrape, its logs and an Alertmanager webhook), through `read_any` and `investigate` (`SECANT_RESEARCH/ingestion/measure.py whole`).
- The learned ranking alone: `train_ranker.py look --final`-style rows, ordered by the shipped weights.
- For each group: right first, named but wrong, named with certainty and wrong, nothing named. Healthy systems: how often a cause is named, and how often with certainty.

## The strategies, and the one chosen before opening
| Strategy | Chosen? |
|---|---|
| As shipped (5b68828 with Phase 2 reading) | the baseline |
| A cause is named only where the learned signs give one service more than half, or a measure of it doubled | yes |
| Two request signs added with their starting weight 6.0: "asks again and again", "answers, then its asker fails" | yes |
| Named with certainty only from a belief of 0.98 (was 0.94) | yes |
| Named with certainty only where the evidence looks like a learned case (distance or pattern) | no: on the learning recordings it lost more certain answers for the same number of wrong ones |
| Retraining at strength 0.01 | no: retraining needs the outside recordings, which can't be downloaded here |
- The chosen strategy is all three "yes" rows together. Every row is still scored on the third test and reported.
- signs.json sha256: dfe75939c0bdd1aa5438de79aa2544c8fe27a0db25b053f9988b427aa832723d
