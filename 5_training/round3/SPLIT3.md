# Round 3: what may be learned from, what is sealed, and what counts as a win

Written on 28 December 2026, 12:45 IST, before any training of round 3 and before any of the sealed archives was unpacked or read. The version to beat is the one `secant-l2/CURRENT.md` names when the candidate is frozen; now that is round 6 (5892c40).

## Aim

Learn from real systems recorded by other people, few and general signs first (`WHY_REAL_FAILS.md`), and judge every choice by leaving out one whole system at a time. Our own recordings only check that nothing gets worse.

## Sealed, opened once

| System | Outages | Licence | Made by |
|---|--:|---|---|
| **ITBench-Lite, SRE part** (ibm-research/ITBench-Lite): the OpenTelemetry demo shop on Kubernetes | 35 | Apache 2.0 | IBM Research |
| **DejaVu system A** (Zenodo 6955909, A1 and A2): production system of an internet provider, faults injected by its engineers | about 188 | CC BY 4.0 | Tsinghua and partners |
| **DejaVu system B** (same record): production system of a bank, faults injected by its engineers | about 158 | CC BY 4.0 | the same |

- Only descriptions, papers, file names and sizes were read. The project looked at ITBench's program repository on 26 December (no recordings are in it) and never at the recordings. DejaVu's name occurs nowhere in the project.
- Checksums: `round3/sealed.sha256`.
- Each is converted after freezing by a script that fixes, before any answer of Secant is seen, which columns mean what. The same files go to both versions. Never handed over: ground truth, fault tables, dependency graphs of faults, and ITBench's own alerts except the time of the first one.
- A right answer names the component the authors name: the service, container, database or machine, whatever measure of it they list. Where they list several, any of them.
- Quiet cases: stretches of A and B at least 30 minutes away from every fault, as many as outages where the data allow it; ITBench's time before the fault where at least ten minutes exist.
- Outages without readings before the fault, or whose component has no reading, request or line at all, are left out for both versions and counted.

## May be learned from

| System | Outages | Licence |
|---|--:|---|
| Online Boutique, Sock Shop, Train Ticket (RCAEval) | 735 | CC BY 4.0 |
| TeaStore, PetShop, Social Network, opened in rounds 1 and 2 | 118 | CC BY 4.0 |
| Train Ticket: AnoMod's part (Zenodo 18342898), DejaVu system D (Zenodo 6955909) | about 168 | CC BY 4.0 |
| Hotel Reservation (Zenodo 15589018), if it can be read | not stated | CC BY 4.0 |
| Our own drawn, recorded and simulated outages of rounds 1 and 2 | | the project's own |

- Not used: DejaVu system C (one database, no services to choose from), NURSE and AIOpsLab's collection (non-commercial licences), Eadro and AIOps 2025 (no licence stated), OpenRCA (no licence stated on the copies found).

## How choices are made

- **Leave one system out:** Online Boutique, Sock Shop, Train Ticket (all three sources together), TeaStore, PetShop, Social Network and Hotel Reservation each take a turn. A model never learns from the system it is scored on.
- Social Network's five outages in which nothing moves stay in; no answer is wrong there for everybody.
- **Score:** the share of outages right with all the evidence, averaged over systems, so that a big set doesn't decide; quiet stretches accused are shown beside it.
- Compared: the plain signs with fixed weights, a straight-line model over the few signs, boosted trees, the network, and round 6 as it is. Round 6 has learned from RCAEval, so on those three systems its figure flatters it.

## The gate before the seal is broken

The best model, inside the whole of Secant, must beat round 6 on the left-out systems that round 6 never learned from (TeaStore, PetShop, Social Network, Hotel Reservation if readable, Train Ticket's new sources): more right in total with p below 0.05, more right in at least two systems, and fewer quiet stretches accused or the same. If not, the round stops there and the seal stays whole for later.

## What counts as a win, fixed now

Whole Secant with the new part against the whole of the version to beat, on the same files, opened once:

1. **The three sealed systems together, all the evidence:** more outages right, p below 0.05 in a paired exact test.
2. **No system loses:** on none of the three fewer right by more than one outage in twenty.
3. **Sure and wrong:** not more, over the three systems together.
4. **Quiet stretches accused:** not more, over the systems that have them together.
5. **Our own recordings** (round 2's 240, opened, and the guard set): not fewer right and not more healthy systems accused than the version to beat, beyond one in fifty; all of Secant's tests pass.

All five, or it is not a win. Every figure is reported. If one of the sealed systems can't be read, it is left out for both, and at least two must remain.
