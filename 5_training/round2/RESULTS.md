# Round 2 of the trained network: how it did

28 December 2026. All figures are the builder's own and not yet marked by the examiner. "Today" is round 5 (35c16ef); the network was frozen in 92e9071 before anything below was opened.

## Answer

- **It is not a win by the rule fixed before training** (`SPLIT.md`), so today's version should stay.
- On 192 new outages of our own test systems it is far better at every amount of evidence, and it accused no healthy system.
- **On two real systems recorded by other people it is no better: 21 of 77 outages for today's version, 19 for the network.**
- So the training taught it our own systems, and that did not carry over to strangers' systems.

## The four conditions

| Condition | Today | Network | Met |
|---|--:|--:|---|
| 1. Real systems, all evidence, more outages right with p below 0.05 | 21 of 77 | 19 of 77 (won 7, lost 9, p 0.80) | **no** |
| 2. Our recordings, all evidence, not fewer right | 128 of 192 | 190 of 192 | yes |
| 2. Our recordings, 50, 25 and 10 percent together, more right | 368 of 576 | 525 of 576 (p < 0.0001) | yes |
| 3. Sure and wrong, not more: real systems | 0 | 0 | yes |
| 3. Sure and wrong, not more: our recordings | 32 | 1 | yes |
| 4. Healthy accused, not more: real systems | 8 of 212 | 2 of 212 | yes |
| 4. Healthy accused, not more: our recordings | 48 of 192 | 0 of 192 | yes |
| 4. At no single amount more than 1 in 20 healthy systems beyond today | | never more than today | yes |

## Real systems (PetShop by Amazon, Social Network by AnoMod's authors)

| Evidence kept | Outages right, of 77 | p | PetShop, of 68 | Social Network, of 9 | Healthy accused, of 53 |
|--:|--:|--:|--:|--:|--:|
| 100% | 21 → 19 | 0.80 | 20 → 16 | 1 → 3 | 5 → 0 |
| 50% | 8 → 8 | 1.0 | 5 → 5 | 3 → 3 | 3 → 2 |
| 25% | 1 → 3 | 0.63 | 1 → 1 | 0 → 2 | 0 → 0 |
| 10% | 2 → 3 | 1.0 | 0 → 0 | 2 → 3 | 0 → 0 |

- Naming the exact node and not only its service, PetShop with all the evidence: 9 → 4 of 68.
- With all the evidence, half of PetShop's outages (32 → 34 of 68) get no name at all.

### The marking was corrected once, after the test was opened

- PetShop's names hold colons (`lambdastatusupdater_AWS::Lambda`). The marking script cut a name at its last colon, read "Lambda", and counted right answers as wrong.
- **The first marking, with that fault, gave 2 → 3 of 77.** It is kept in `results_first_marking/`. Both markings fail condition 1.
- One line of the marking script changed. No answer of either version changed, and nothing on our own recordings changed. The rule that any node of the right service counts was in the converter before the test was opened.

### Why both fail there (looked at after the test, nothing was changed)

1. **Nobody says who asks whom.** PetShop hands over readings only, no requests. The network then blames the entrance: the address in front of the shop got 11 of its 18 wrong names. In all ten outages where the adoption service (payforadoption) got slow it missed, where today's version got 7.
2. **Very few readings.** PetShop has one reading in five minutes, so three after the alarm. The right service's own numbers moved clearly in 52 of the 68; in 24 of those 52 each version still named nobody.
3. **Some kinds are missed almost whole.** Slow search service (0 → 0 of 10), failing pet list (0 → 0 of 10), slow database table (0 → 0 of 6).
4. **Social Network: six of nine leave no failed request.** Three killed services and three small caches show nothing in the requests, and neither version names anybody. The three stopped services: 1 → 3 of 3.

## Our own new recordings (192 outages, 48 healthy systems)

| Evidence kept | Outages right | p | Six new kinds, of 96 | The kinds aimed at, of 64 | Healthy accused, of 48 | Sure and wrong |
|--:|--:|--:|--:|--:|--:|--:|
| 100% | 128 → 190 | < 0.0001 | 75 → 95 | 30 → 64 | 15 → 0 | 13 → 0 |
| 50% | 128 → 187 | < 0.0001 | 75 → 95 | 26 → 61 | 24 → 0 | 14 → 0 |
| 25% | 113 → 175 | < 0.0001 | 60 → 89 | 28 → 55 | 9 → 0 | 5 → 0 |
| 10% | 127 → 163 | < 0.0001 | 61 → 78 | 38 → 54 | 0 → 0 | 0 → 1 |

- These come from the same recorder as part of the practice, so the network knows their style. The real systems count for more.
- The kinds aimed at were practised; only the six new kinds were not.
- One of the six, a log that floods, resembles an older kind and has a rule of its own in this version. Without it: 112 → 174, 112 → 172, 99 → 160 and 111 → 147 of 176.
- Weakest with a tenth of the evidence: a name lookup that is gone, 0 → 5 of 16.

## Does stated confidence match?

| Test | Version | Named | Right | Average said | MEDIUM or higher, right |
|---|---|--:|--:|--:|--:|
| Our own | today | 737 | 67% | 47% | 103 of 135 |
| Our own | network | 757 | 94% | 47% | 183 of 184 |
| Real | today | 91 | 35% | 45% | 1 of 1 |
| Real | network | 89 | 37% | 45% | 3 of 3 |

- On the real systems a stated 45% was right about 36% of the time.

## What was left out

- Three runs of Social Network whose fault hits the whole machine: their authors name no service.
- AnoMod's Train Ticket part: not converted, so not opened by Secant and not counted. It was only ever meant to be shown apart.
- PetShop's own map of services was not handed over, as fixed before.

## What a next round would need

1. Reading who asks whom from readings alone, or from a map that the people who run the system hand over.
2. Practice with one reading in minutes, not seconds, and with cloud parts (functions, queues, tables, entrances).
3. **Another real system that nobody has opened.** PetShop and Social Network are used up: they may be learned from, but they can't test again.
4. Practice from more real systems. More of our own drawn outages won't settle it.

## Checks

- Secant's 818 tests passed on the frozen version, and 821 with three new ones. The new tests cover the new rules (a service nobody reaches, a flooding log, a service that always asks twice).
- The guard on older cases passed: every group as good as before or better.
- `SECANT_PLACES=signs` gives round 5's exact answers (checked on 370 cases), `SECANT_PLACES=network` this network.

## Do it again

`real2.py <petshop dataset> <SN_data> <out>` converts, `live2.py` recorded our own set, `final2.py run real`, `final2.py run live`, `final2.py read`, then `why_real.py`.

- PetShop: amazon-science/petshop-root-cause-analysis, CC BY 4.0.
- AnoMod: Zenodo 18342898, CC BY 4.0.
