# A trained network for finding the sick service: what was tried and how it did

28 December 2026. All figures are the builder's own and not yet marked by the examiner. "Today" is round 5 (35c16ef).

## Answer

- **It is not proven better by the rule fixed before training** (`SPLIT.md`), so it should not replace today's weights yet.
- On 184 new outages of our own test systems it is far better when evidence is missing, and about the same with full evidence.
- On TeaStore, a shop recorded by other people, both versions are weak: 11 and 14 of 41 outages found. This is the more important result.

## Final test 1: our own recordings (184 outages, 32 healthy systems, opened once)

| Evidence kept | Today right | Network right | p | Healthy accused, of 32 | Sure and wrong |
|--:|--:|--:|--:|--:|--:|
| 100% | 180 | 183 | 0.25 | 3 → 2 | 0 → 0 |
| 50% | 174 | 182 | 0.008 | 7 → 5 | 0 → 0 |
| 25% | 116 | 180 | < 0.0001 | 5 → 4 | 0 → 0 |
| 10% | 107 | 168 | < 0.0001 | 0 → 6 | 0 → 0 |

- Six kinds of fault that no version had met (96 outages): 93 → 95, 88 → 94, 57 → 92 and 54 → 85.
- With a tenth of the evidence it accuses 6 healthy systems of 32, today's version none (p 0.03). All six answers are marked LOW.
- We drew both the practice and these systems ourselves, so they fail in ways we thought of. That is why the next table counts for more.

## Final test 2: TeaStore (41 outages and 41 quiet stretches, opened once)

| Evidence kept | Today right | Network right | p | Quiet stretches accused, of 41 | Sure and wrong |
|--:|--:|--:|--:|--:|--:|
| 100% | 11 | 14 | 0.25 | 29 → 9 (p < 0.0001) | 12 → 7 |
| 50% | 11 | 9 | 0.69 | 28 → 13 (p 0.0003) | 11 → 6 |
| 25% | 13 | 11 | 0.69 | 21 → 12 (p 0.04) | 11 → 5 |
| 10% | 13 | 9 | 0.29 | 3 → 7 (p 0.13) | 6 → 2 |

- The authors' 24 main runs alone, full evidence: 6 → 7 outages, quiet stretches accused 17 → 6, sure and wrong 8 → 4. The other 17 are their earlier runs.
- With seven services, a blind guess finds about 6 of 41.
- No difference in outages found is beyond chance. Fewer false accusations are.

### Why both fail there (looked at after the test, nothing was changed)

1. **The sick service goes quiet.** In all 34 outages of a service that takes requests, the service came back too small to work or not at all, and lost more than nine tenths of its requests (typically 66 → 2 in five seconds). In 30 of the 34 the front page stayed at least three quarters as busy as before, and the errors showed at the callers. Neither version reads "its callers are still there, but nobody reaches it any more" strongly enough.
2. **A bystander gets busy.** Callers then ask the registry again and again. It goes from no requests to about 60 in five seconds, and the network blames it.
3. **The database has no requests of its own.** In all 7 outages of the database both versions name the service in front of it. These 7 are all the network's sure and wrong answers.
4. **Throttling is not read.** The readings hold a share of time throttled (0 → 68% for the database), but no sign uses that name.

## Does stated confidence match?

| Test | Version | Named | Right | Average said | MEDIUM answers right |
|---|---|--:|--:|--:|--:|
| Our own | today | 651 | 89% | 48% | 185 of 185 |
| Our own | network | 745 | 96% | 49% | 293 of 293 |
| TeaStore | today | 238 | 20% | 47% | 5 of 45 |
| TeaStore | network | 197 | 22% | 46% | 3 of 23 |

- All levels of evidence are counted together; "named" includes healthy systems accused.
- Confidence does not carry over to an unfamiliar real system. A MEDIUM there was right about one time in ten in both versions.

## What was tried

| Model | Score on the choosing side |
|---|--:|
| today's weights as shipped (they have seen part of this side) | 0.802 |
| today's method, fitted again on the learning side | 0.812 |
| network on today's 62 signs only | 0.80 to 0.85 |
| straight-line model over all 115 numbers | 0.908 |
| boosted trees (scikit-learn) | 0.909 |
| network without listening to neighbours | 0.917 to 0.921 |
| network that listens to callers and callees, one start | 0.915 to 0.931 |
| three of those averaged (chosen) | 0.932 |

- Most of the gain comes from the new numbers (`secant_court/soft.py`) and wider practice, about 2 points from the network itself.
- Practice: 1,862 drawn systems, 449 recordings, 735 RCAEval outages, 22,400 simulated ones, and thinned and damaged copies. Sources and licences are in `SPLIT.md`, the choice in `CHOICE.md`, the settings in `settings/`.

## What would be needed for a win

1. Practice outages in which a service comes back too small or not at all, callers carry on, and a lookup service gets busy.
2. A way to name a database that only its caller sees.
3. Reading throttling, and requests that vanish while the caller stays busy.
4. **Another real system that nobody has opened.** TeaStore is now used up: it may be learned from, but it can't test again.
5. Holding back on quiet systems when only a tenth of the evidence is left.

## Try it, switch back

- `SECANT_PLACES=signs` gives today's weights and exactly round 5's answers (checked on 140 cases). `SECANT_PLACES=network`, the default on this branch, uses `secant_court/net.npz`.
- Order of the scripts: `build.py` (tables), `simulate.py`, `train.py`, `compare.py`, `export.py`, `product.py` (the whole of Secant on recordings), `final_live.py` (records the final test), `teastore.py` (converts TeaStore), `final.py run`, `final.py read`, `sureness.py`.
- Only numpy, DuckDB and scikit-learn are used. Four processors were enough; one network takes about two minutes.

## TeaStore

"Detecção de erros e localização de causas em microsserviços", Zenodo 23787391, CC BY 4.0. Converted by `teastore.py`: requests, readings and Kubernetes warnings 10 minutes before to 5 minutes after each fault. Left out: the version and fault fields, the roll-out events and the authors' own diagnoses, because they give the answer away. Only the server's side of each call was kept, as in our own recordings.
