# Round 3: what real systems taught, and what the sealed test said

28 December 2026. All figures are my own; the examiner has not marked any of them.

## In short

- **The rule was not met.** The version frozen before the test won four of the five conditions and lost the fifth, so it is no win.
- **The gain on real systems is real.** On three systems nobody here had opened, it named the right part in 90 of 356 outages; round 7 did in 69 (34 won, 13 lost, p 0.003).
- **What it broke:** 73 of 1,918 older cases of our own (net), mostly outages whose cause stands in the log lines, like wrong replies and wrong keys. Separately, 66 of 1,269 messy cases, mostly those with missing or contradictory data.
- **It is repaired.** The repaired version loses 4 of those 1,918 and gets 97 of the 356. But the three systems were already open by then, so 97 is no proof. Only the examiner's hidden cases can give one.
- **No network goes in.** Plain signs with learned weights did better than trees and than both networks on the opened systems.

## What was built

- `secant_court/points.py`: 16 plain signs get points on top of what Secant already believes, and may put another service first.
- Whether anybody is named stays exactly as it was. A service put first by the points is never sure.
- `SECANT_POINTS=off` gives round 7 as it is.

## The sealed test (opened once, after freezing commit 9de96c2)

| System | Outages | Round 7 | Frozen version | Won, lost | Repaired later (no proof) |
|---|--:|--:|--:|--:|--:|
| Internet provider (DejaVu A) | 188 | 9 | 14 | 5, 0 | 16 |
| Bank (DejaVu B) | 158 | 60 | 76 | 29, 13 | 81 |
| IBM's test shop (ITBench-Lite) | 10 | 0 | 0 | 0, 0 | 0 |
| **Together** | **356** | **69** | **90** | **34, 13** | **97** |

- **Quiet stretches accused:** 92 of 115 by every one of the three versions. That is bad, and the points don't touch it. The bank's 1,933 readings always hold something that jumps.
- **Sure and wrong:** none, by any version.
- **IBM's shop:** 25 of 35 incidents were left out for every version: 24 have fewer than five readings before their first alert, one has no alert about the shop.
- **No quiet stretches exist for the internet provider:** it was recorded only around its faults.
- The Kubernetes events of IBM's shop were not handed over, because they name the tool that broke it.

## The five conditions

| Condition | Frozen version | |
|---|---|---|
| 1. More right on the three together, p below 0.05 | 69 to 90, p 0.003 | met |
| 2. No system loses more than one in twenty | none lost | met |
| 3. Sure and wrong not more | 0 and 0 | met |
| 4. Quiet stretches accused not more | 92 and 92 | met |
| 5. Our own recordings not worse beyond one in fifty | my 240: 128 to 135 of 192, fine. Older cases: 1,665 to 1,592 of 1,918, too many lost | **not met** |

- **My mistake:** the older cases should have been run before the seal was broken, not beside it. The result would have been the same, but the repaired version could then have had an unseen test.

## Other models on the same three systems

Who is put first, without asking whether to name anybody, of 356:

| Model | Right |
|---|--:|
| By chance | 18 |
| Round 7's own order | 79 |
| Small network on the same signs | 91 |
| Boosted trees on the same signs | 101 |
| **Signs with learned points (frozen)** | **107** |

- Round 2's network inside the whole of Secant: 57 right against round 7's 69. It accuses fewer quiet stretches, 56 of 115 against 92.

## Leaving out one whole system at a time (whole Secant)

| System left out | Outages | Round 6 | Frozen | Repaired |
|---|--:|--:|--:|--:|
| TeaStore | 41 | 11 | 33 | 37 |
| PetShop | 68 | 25 | 34 | 33 |
| Social Network | 9 | 1 | 2 | 2 |
| Hotel Reservation | 200 | 87 | 103 | 86 |
| Train Ticket (DejaVu D) | 156 | 43 | 68 | 68 |
| **Together** | **474** | **167** | **240** | **226** |

- Quiet stretches accused: 41 of 108 by all three.
- TeaStore, sure and wrong: 12, then 5, then 2.
- **A caution:** I chose the signs while looking at these systems, so these figures flatter them. The sealed test shows by how much: the gain there is smaller.
- The repair gives back what was won on Hotel Reservation.

## The repair, and what it was judged by

Chosen on the older cases and on left-out systems only, never on the three opened ones:

- **Missing readings blame nobody.** The frozen version counted readings that stop as a sign. With gaps in the data it accused whoever had the gap.
- **Small swings are no lead.** Where nothing moves more than usual, the biggest swing is only noise.
- **Where log lines say something new, Secant's own order counts about three times as much.** The points read numbers; Secant reads the lines.

| Our own cases | Of | Round 7 | Frozen | Repaired |
|---|--:|--:|--:|--:|
| Older cases, known kinds | 1,008 | 981 | 949 | 982 |
| Older cases, other kinds | 910 | 684 | 643 | 679 |
| Healthy systems left alone | 434 | 426 | 426 | 426 |
| Messy and damaged cases | 1,269 | 1,136 | 1,070 | 1,138 |
| ... of these: missing data | 173 | 123 | 83 | 114 |
| ... of these: contradictory data | 40 | 30 | 0 | 30 |
| ... of these: several faults at once | 54 | 36 | 45 | 45 |
| My 240 recordings, outages | 192 | 128 | 135 | 135 |

- All of Secant's tests pass, with 13 new ones.
- **The standing guard still says no**, because it allows no loss at all: 679 against 684 among the other kinds.
- The 9 lost cases with missing data are one outage in nine forms.

## What is still weak

- **When to name nobody.** Round 7 and this version accuse 92 of 115 quiet stretches at the bank and 29 of 41 on TeaStore. This is now the largest fault on real systems, larger than the order.
- **Machines and databases side by side**, without requests or log lines, as at the internet provider: 16 of 188 at best.
- **IBM's shop:** none of 10, and the right service is hardly ever among the first three. Its faults are feature switches and cut connections that move few readings.

## Files

- `../WHY_REAL_FAILS.md`: why the real outages were missed, case by case.
- `SPLIT3.md`: the split and the rule, written first. `frozen_commit.txt`: what was frozen, and when.
- `verdict.txt`, `verdict_repaired.txt`, `verdict_network.txt`; `gate.txt`, `gate_repaired.txt`; `converted_*.txt` with checksums; the scripts and every answer as JSON.
- `../secant-round3-real-signs.zip`: the repaired version as patches on round 7.

## Data and licences

- DejaVu A, B and D: Zenodo 6955909, CC BY 4.0. ITBench-Lite: IBM Research, Apache 2.0. Hotel Reservation: Zenodo 15589018, CC BY 4.0.
- Not used: collections with a non-commercial licence or none stated (NURSE, AIOpsLab's, Eadro, AIOps 2025, OpenRCA), and AnoMod's Train Ticket, where nearly every fault hits one service.
- **Changed in the converters before the system in question gave any answer:** the bank's "rr" is the share of requests that got a reply, not their number; quiet stretches are taken only where something was recorded; IBM's request counters, refreshed every second reading, are smoothed over two.
- **Not quite as the split says:** IBM's converter was finished after the first answers on the internet provider were in. None on IBM's shop had been seen.
