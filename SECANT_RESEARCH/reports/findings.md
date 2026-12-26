# Findings, 27 December 2026

Engine `51c8cea12a8ab8c9`. Kinds of evidence are never added together: published incidents, outside research data, recordings of the test shop, and changed copies each have their own numbers.

## What was collected

| | |
|---|---|
| 1. Sources discovered | 252 postmortem pages, 52 status feeds, IncidentDB with 448 status reports, 60 repositories, 62 papers, 17 datasets |
| 2. Sources inspected | 198 readable pages, 42 readable feeds, 58 repositories, 62 papers, 7 datasets opened and 10 more judged by their description |
| 3. Incidents read from their source | 303, from 2011 to 2026: 174 official postmortems, 128 official status reports, 1 secondary source. 1,945 more status reports were found; their cause was not read, so they count as nothing |
| 4. Repositories inspected | 58 of 60 |
| 5. Papers inspected | 62, at the level of their abstract |
| 6. Datasets acquired | RCAEval, Loghub, Loghub-2.0, OpenStack-RCA-Bench, a benchmark for finding code from logs, IncidentDB, MSDS |
| 7. Records extracted | 303 incidents, 735 RCAEval failures scored, 5,480,952 log lines counted |
| 8. Failures rebuilt | 57 recordings of 19 kinds in the test shop, 83 outages retold on a data platform |
| 9. Changed or made-up cases | 492 variations of the recordings, 210 incidents of the data platform |

## 10. Classes of failure

First class of the 303 incidents, the one closest to the cause:

| Class | Incidents |
|---|--:|
| Infrastructure or configuration change | 115 |
| Another service or interface fails | 66 |
| Fault in code or a library | 49 |
| Credentials, permissions, names | 30 |
| Power, cooling, cable, hardware | 22 |
| Schema or contract change | 11 |
| Data wrong or missing | 5 |
| Query or transformation wrong | 4 |
| Job or stream stops | 1 |
| Google Cloud service | 0 as first class, 28 as second |

Companies publish outages of services, seldom faults in data. The classes about data are thin, and most data cases here are our own.

## 11. Quality of the data

| Dataset | Verdict |
|---|---|
| RCAEval | Best outside test. The authors injected the faults, so the answer is known. It names one service and holds no changes, queries or ledger |
| IncidentDB | A useful list of addresses. Its causes are the status updates again (440 of 448), its repairs are one text per company (10 texts), its configurations are made from a template. So only date, title and address were used. 35 incidents were added from it, each confirmed on the official page |
| MSDS with the labels of AERCA | Measurements and logs of five machines and 11,000 traces of an OpenStack with injected faults, complete and undamaged. 72% of the labelled readings are marked abnormal, and the labels name measurements of machines, not a cause. Not used for a score |
| AERCA | Code for a method in PyTorch, with made-up number series. Inspected, not run |
| SWaT, named by AERCA | A water plant. Given out only after a request form |
| OpenStack-RCA-Bench | 64 failures in logs with known causes. A good next test |
| Loghub, Loghub-2.0 | Good for reading logs. Causes only for Hadoop |

No organisation published raw readings with its incident.

## 12. Results

### Which service is at fault

Two tests on small systems, each drawn at random, run and broken on purpose. Each test was written down first and opened once. Share with the faulty service first, and among the first three. "Sure" is how many of the answers given with certainty were right.

| Test, with readings, logs and requests | Failures | Learned order | Weights before | Rule | BARO | Sure |
|---|--:|--:|--:|--:|--:|--:|
| **First**, kinds learned from | 80 | 96.3%, 100% | 60.0%, 83.8% | 47.5%, 73.8% | 51.3%, 76.3% | 61 of 62 |
| First, kinds never learned | 56 | 73.2%, 98.2% | 53.6%, 83.9% | 39.3%, 71.4% | 55.4%, 85.7% | 36 of 42 |
| **Second**, kinds learned from | 102 | 95.1%, 99.0% | 54.9%, 81.4% | 38.2%, 70.6% | 52.9%, 82.4% | 81 of 81 |
| Second, four kinds never learned | 24 | 41.7%, 75.0% | 45.8%, 79.2% | 37.5%, 66.7% | 45.8%, 75.0% | 7 of 12 |

- **The first test** was opened on 26 December with 48 signs. Three rules came out of its misses, so its systems now belong to learning.
- **The second test** was opened on 27 December. It shows that known kinds are found and that new kinds are not: there the learned order is no better than what it replaced.
- BARO reads measurements only. With measurements only, the second test has 55.6% for Secant and 51.6% for BARO.

Other sources. The first two were kept for the first test and are a second look now:

| | Failures | Learned order | Weights before | Rule | BARO | Sure |
|---|--:|--:|--:|--:|--:|--:|
| OpenStack-RCA-Bench, logs | 35 | 88.6%, 91.4% | 68.6%, 91.4% | 68.6%, 91.4% | reads no logs | 29 of 31 |
| MSDS, logs | 16 | 100%, 100% | 81.3%, 81.3% | 81.3%, 81.3% | reads no logs | 13 of 13 |
| Test shop, all evidence | 24 | 87.5%, 100% | 62.5%, 79.2% | 50.0%, 83.3% | 79.2%, 87.5% | 15 of 15 |
| Variations of the shop, readings | 193 | 74.6%, 87.0% | 52.8%, 69.4% | 42.0%, 67.4% | 66.3%, 81.3% | 31 of 31 |

**RCAEval belongs to learning now.** Each case was scored with weights that had not seen its system, in any part of RCAEval ([rcaeval_by_system.json](rcaeval_by_system.json)). This is a check during development, because the signs were made while looking at these failures:

| RCAEval | Readings | With logs |
|---|--:|--:|
| RE1, three systems | 96.8%, 96.8%, 96.0% | no logs |
| RE2, three systems (Online Boutique, Sock Shop, Train Ticket) | 95.6%, 95.6%, 97.8% | 94.4%, not used, 97.8% |
| RE3, faults in code (same order) | 90.0%, 33.3%, 93.3% | 100%, 100%, 100% |

### Is something wrong at all

Healthy stretches before a fault, in which a service was marked as clearly abnormal:

| | Before the fixes | Now |
|---|--:|--:|
| Test shop | 11 of 57 | 5 of 57 |
| Changed copies | 120 of 435 | 58 of 435 |
| Public recordings | 22 of 270 | 14 of 270 |

In the 28 healthy systems of the two tests, a service was named with certainty once: a busy system in which it lost time.

Where the faulty service sends nothing at all, something else is still marked as clearly abnormal in 44 of 48 copies, as before the fixes.

### Reading single log lines

Lines that others have labelled. The rules were made on Apache, Hadoop and the first half of BGL; this is the part kept for the test, opened once:

| Log | Lines | Result |
|---|--:|---|
| Zookeeper | 74,273 | 99.2% of the lines grouped as their label says, 85 of 89 kinds of line found |
| OpenStack | 207,632 | 50.5% of the lines, 43 of 48 kinds of line |
| BGL, second half | 118,699 | Every one of the 5,939 lines that operators marked as an alert is noticed. Only 28.3% of what Secant calls trouble is such an alert |

### Faults in data

**On a seed never used before** (20270227, 663 incidents built by us, engine frozen before): 618 right (93.2%), without the ledger 600 (90.5%). The first version of Secant gets 499 and 463. Of the answers it was sure of, 416 of 417 were right with the ledger, 269 of 270 without. An innocent change was blamed once with the ledger, 7 times without.

On the incidents whose misses led to the fixes, so no new test:

| | Before the fixes | Now |
|---|--:|--:|
| 663 incidents, seed 20270103 | 617 | 619 |
| The same without the ledger | 597 | 599 |
| 293 incidents, seed 20261226 | 254 | 255 |

### Not measured

- The whole chain of causes: no outside data states it in a form that can be compared.
- Repair advice: there is none at Level 1.

## 13. Main weaknesses

1. **Kinds of fault it has never learned:** 10 of 24 in the second test. Being sure does not protect there: 5 of 12 sure answers were wrong.
2. **A service that answers without the content** (1 of 6): the caller fails and is blamed.
3. **A service that asks the same thing many times** (1 of 6; BARO 6): how often a service asks is not a sign yet.
4. **One caller and one refusal** look the same from both sides: an expired credential and a wrong key can't be told apart without another caller or a log line.
5. **Readings alone:** 55.6% in the second test. Code faults in Sock Shop 33%.
6. **A change that is not on the map:** after a truthful answer to its question, 16 of 27 are found; 11 are months old and stay unfound.
7. **At least ten earlier readings are needed.**
8. **The systems of both tests are small and made by us.** They show that the method works on a system it hasn't seen, not how it does in a real company.
9. **No real incident with queries, ledger and history was found in public.** All data cases are built by us.

## 14. What to do next

| | Step | Why | Test |
|---|---|---|---|
| 1 | Notice when a case is unlike everything learned, and then not be sure | weakness 1 | new kinds, never recorded before |
| 2 | Count how often a service asks another, compared with its healthy hours | weakness 3 | the same third test |
| 3 | Tell "no answer" from "an answer the caller can't use" | weakness 2 | the same third test |
| 4 | Compare a service that loses time with how much more it is asked | the busy healthy system | healthy systems of the third test |
| 5 | Try Secant beside one real data team, read-only | weaknesses 8 and 9 | their own past incidents |

Steps 1 to 4 change the engine. Both tests are used up, so a new claim needs a third one with other kinds of fault.
