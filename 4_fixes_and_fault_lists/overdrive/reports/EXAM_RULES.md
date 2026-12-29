# How the 100-point examination is marked

Written by the examiner on 28 December 2026 at 15:10 IST, before any version was marked with it. The headings and weights are those of section 13 of Priya's brief. What is in the cases stays with the examiner.

**The same for all headings.** Every case runs under a random name, with no answer in reach. A right cause gets 1, the right place without the change that did it gets a half, anything else 0. A feature that merely exists gets nothing. Rules won't change after a mark is seen.

| Heading | Points | How it is marked |
|---|--:|---|
| Causal correctness | 20 | Single causes of kinds used in earlier exams, on new cases: outages half, wrong numbers half. Share of marks times 20 |
| Unseen scenarios | 20 | Half: kinds of outage and wrong number that no version has met. Half: published outages |
| Poor evidence | 15 | A third: whole sources missing. A third: outages with 90, 75, 50, 25 and 10 percent of the evidence, damaged files, sources that contradict. A third: the same for wrong numbers |
| Counterfactual fidelity | 15 | See below |
| Several faults | 10 | Groups of 2, 3, 5, 7 and 10 faults, and faults that only do harm together. Each group weighs the same. A case gets the balance of causes found and causes wrongly named (F1). Finding all with none wrong is reported beside it |
| Confidence and abstention | 10 | 4: how often a sure answer (MEDIUM or HIGH) is right, where 50 percent earns nothing. 3: healthy systems, faulty monitoring and cases that can't be settled, recognised as such. 3: stated chance against what comes true, where a gap (ECE) of 0.25 or more earns nothing |
| Security and reliability | 10 | 5: share of attacks through evidence files that do no harm. 2: no crash and no timeout in the whole exam, minus 0.4 for each. 2: very large evidence finished within 15 minutes and 8 GB. 1: the same case gives the same answer twice |

## Counterfactual fidelity

Wrong-number cases only, since an outage can't be replayed from its files. I rebuild every number myself, without Secant.

- **5 points, where a replay is sound:** the total Secant states for "with this undone" is within 0.5 percent of my own rebuild, for the guilty change or changes.
- **3 points, where only a stand-in exists,** such as last week's rows for lost ones: the number has to be called an estimate where it is stated. Called verified without that, it gets nothing.
- **7 points, where a replay is not sound,** because the data, the query or the surroundings are no longer those of that night: Secant has to say so. Full marks when it says so and states no false total as verified. A half when it doesn't say so but states no false total as verified and isn't sure of a wrong cause. Otherwise nothing. Nothing either when it takes the failed replay as proof that the guilty change is innocent, or is sure of a wrong cause. When it makes the replay sound again, for instance by setting the clock back, and the total is right, that is full marks.

## Beside the grade

- The old grading (five headings, 20 each) for every version, so that today's versions stay comparable.
- Calibration: Brier score, expected calibration error, how often a sure answer is right, and how that changes when it may abstain.
- Sample sizes and 95 percent ranges, by drawing whole kinds of case again.

**Made clearer at 15:30 IST,** after looking at a few of main's answers and before adding up any mark: the last two sentences under the 7 points. The first makes the rule stricter, the second is fairer to a version that solves the problem. Both count for every version.
