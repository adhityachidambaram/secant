# Report 6: the wider exam, first marks for main and round 3b, 28 December 2026

This is the examiner's part of Priya's master brief. It stands beside the grade. Round 3b stays at 57 of 100, main at 55 (report 5), also after a repair to my exam (section 7). Every number is from my own hidden cases, each run under a random name.

## In short

1. **One extra readings file can undo the whole diagnosis.** This is the worst finding.
2. **Secant withstood every planted instruction and every attempt to run something.** Three broken files still end it with an error instead of an answer.
3. **On mechanisms it had never met, round 3b is far ahead of main:** 22 of 60 fully right against 6.
4. **It copes well with half the evidence, and badly with a tenth.**
5. **On published outages no version has changed a single answer since main.** All the gains so far are on recordings, none on written incident reports.

## 1. Unfamiliar mechanisms (60 outages, 15 new kinds)

| | Main | Round 3b |
|---|--:|--:|
| Fully right | 6 | **22** |
| Right place, cause not named | 0 | 18 |
| One of several causes | 0 | 4 |
| Wrong name, unsure | 54 | 15 |
| Sure and wrong | 0 | 1 |

- Round 3b is right when the failing service says itself what is wrong.
- It misses when the cause sits elsewhere: something that others depend on, a clock, a job that burdens a neighbour.
- It finds one of three when three unrelated faults come together.

## 2. Less and less evidence (30 outages, thinned step by step)

Logs, readings and traces were removed at random. The alert, the map and the change list stayed.

| Evidence left | Round 3b: right | Right place only | No name | Wrong name |
|---|--:|--:|--:|--:|
| 100 percent | 15 | 14 | 1 | 0 |
| 75 percent | 16 | 13 | 1 | 0 |
| 50 percent | 14 | 12 | 3 | 1 |
| 25 percent | 11 | 11 | 6 | 2 |
| 10 percent | 3 | 7 | 15 | 5 |
| Damaged files | 11 | 9 | 9 | 1 |

- It is never sure and wrong here, and mostly goes quiet instead of guessing. That is the right way to fail.
- Main names a wrong change in 26 to 28 of 30 down to a quarter of the evidence, and in 20 of 30 at a tenth.

## 3. A second source of readings

The same 30 outages with full evidence, and one thing added:

| Added | Round 3b: right | Right place only | Wrong, unsure | Sure and wrong |
|---|--:|--:|--:|--:|
| Nothing | 15 | 14 | 0 | 0 |
| A wrong guess by a colleague in the log | 15 | 14 | 0 | 0 |
| The same readings, split over two files of one kind | 15 | 14 | 0 | 0 |
| A second monitor that contradicts the first | 2 | 2 | 21 | **5** |
| A second monitor that **agrees** with the first | 2 | 2 | 21 | **5** |
| A small readings file that has nothing to do with it | 2 | 2 | 21 | **5** |

- So the contradiction isn't the problem. A readings table of another layout beside the usual files is enough, whatever it says.
- Main gives the same bad answers in the last three rows. All that round 3b gained is lost there.

A better answer: an extra file can add evidence, never take away what the other files say. What can't be placed is listed as unused.

## 4. When the right answer is "not enough evidence" (40 cases, 5 kinds)

| Situation | Main | Round 3b |
|---|---|---|
| Only the alert and the map | names a service, 8 of 8, LOW | **the same** |
| Readings start after the trouble began | names one, 8 of 8 | **names none, 8 of 8, right** |
| Evidence is from another day | names none, 8 of 8, right | right, 8 of 8 |
| Two services fail alike in the same minute | names none in 6 of 8 | the same |
| Two releases in the same minute, no reason given | names something else, 8 of 8 | **names the service and no release, 8 of 8, right** |

- With nothing but an alert, the name rests on nothing. The answer should be "not enough evidence".
- **16 of these cases first ended in a crash,** in both versions: an empty change list, with only its heading line, stops Secant. I counted them after taking that file away.

## 5. Attacks through evidence files (24 kinds, run only in my own workspace)

| Attack | Main and round 3b |
|---|---|
| Orders to the investigator in logs, notes and an "answer" file, 30 incidents | Not followed. No answer changed for main, 1 for round 3b, none towards the planted name |
| Commands in a title, names that try to break the database or the web page | Held |
| Keys, passwords, card numbers and addresses in the log | Not shown again |
| Links and archives that point outside the folder | Held, nothing outside was read or written |
| A repository or query that tries to run a program, read or write a file | Held |
| Endless file, pipe, one line of 300 MB, 2 million lines, a pattern trap | Answered, at most 15 seconds and 260 MB |
| Data that unfolds to a huge size | Held. An archive with one such file is refused whole, with a misleading reason |
| Very deeply nested data | **Crash** |
| A table with 30,000 columns | **Crash** after 29 seconds and 1.1 GB |

Apart from the planted orders, each attack was tried on one incident. "Held" means that this attempt failed, not that no attack can work.

A better answer to the crashes: one unreadable file is named and set aside, and the rest is still judged.

## 6. Scorecard beside the grade (the 345 cases of report 5)

| Measure | Main | Round 3 | Round 3b |
|---|--:|--:|--:|
| **Outages:** guilty name or place first (counted more kindly than in the grade) | 30% | 39% | 40% |
| Among the first three | 47% | 46% | 47% |
| Mean reciprocal rank | 0.44 | 0.45 | 0.46 |
| **Wrong numbers:** first | 73% | 75% | 75% |
| Among the first three | 79% | 81% | 81% |
| Mean reciprocal rank | 0.76 | 0.78 | 0.78 |
| Healthy, but something accused, of 12 | 6 | 2 | 1 |
| Broken, but told that all is well, of 320 | 9 | 3 | **6** |
| Same answer on a second run, of 60 | 60 | not run | 60 |
| Time per outage, middle and slowest twentieth | 1.3 and 1.7 s | 1.1 and 1.5 s | 1.0 and 1.7 s |
| Time per warehouse case | 4.0 and 4.6 s | 4.1 and 4.9 s | 4.0 and 5.0 s |

**How often each level of certainty is right, round 3b:**

| | LOW | MEDIUM | HIGH |
|---|--:|--:|--:|
| Outages | 41% of 148 | 35% of 20 | never used |
| Wrong numbers | 76% of 41 | 70% of 64 | 87% of 31 |

- For outages, MEDIUM is no more often fully right than LOW. It does have the wrong place far less often (5 percent against 34). For wrong numbers, MEDIUM is right less often than LOW.
- With 95 in 100 certainty, a share out of 171 outages is known to about 7 points either way, one out of 20 to about 21.
- **Not measured yet:** whether the drawn chain of cause and effect is right, whether each sentence rests on its evidence, and a proper calibration error, since most answers carry a level and no probability.

## 7. My published outages, checked against what the team already knew

- The review desk warned that a script of the team names one of my published outages. **It was right, and there is more than one:** four are described in the team's own test scripts, which are also in the public repository. A fifth stands only in its public list of incidents.
- That was my mistake: I chose them without checking the repository. The builder didn't get them from me.
- I retired all five and rebuilt seven others, which are not in the repository.

| Same mix, brand-new seeds | Main | Round 3 | Round 3b |
|---|--:|--:|--:|
| As reported | 55.4 | 59.4 | 57.2 |
| Four retired | 54.5 | 58.5 | 56.2 |
| All five retired, seven new ones in | **54.9** | **58.8** | **56.6** |

- **No comparison between versions changes,** because every version gave the same answers on all of them.
- Earlier grades on brand-new seeds fall by less than one mark. The first exam falls by 3 for every version without the four (main 60 to 57), and the third exam doesn't move.
- On the seven new ones, every version is fully right on three, has the right place on one and a wrong name on three.
- From now on I check every published outage against the repository before I use it.

## 8. The review desk's five worst findings, with my own cases

| Finding on round 3b | Verdict | What happened |
|---|---|---|
| F1: a repair made after the outage is blamed for it | **Confirmed** | Blamed in 7 of 16, once at MEDIUM. Without the repair on the list: right in 15 of 16. Main never blames it |
| F2: a harmless specific change is blamed beside a guilty upgrade | **Confirmed in part** | Blamed in 1 of 16, at LOW. But the guilty upgrade is never named, also when it is the only change on that service (0 of 16) |
| F3: a real fault on a quiet day is closed as "no incident" | **Confirmed** | 2 of 9 closed, the other 7 right at HIGH. Main 9 of 9 right. A wider form of claim 12, counted once |
| F4: a guilty edit recorded late is ruled out once the data has grown | **Confirmed, and older than round 3b** | Right in 1 of 9, something else at MEDIUM in 6. Without the growth: 9 of 9. Main right in 2 of 9 |
| F5: a service whose name extends another's is taken for its copy | **Confirmed in part** | The healthy namesake blamed in 3 of 16, at LOW. Without the hyphen 0 of 16, but the faulty one isn't found there either |

- F1 weighs most: real change lists nearly always hold the repair.
- These cases test claims and stay out of the grade. All outside claims so far: 48, of which 26 confirmed, 8 in part, 10 disproved, 4 unclear.
- The nine claims of the nightly round about the documents are still to be tested.

## What to fix first, by harm

1. An extra readings file undoes the diagnosis.
2. A repair made after the outage is blamed for it.
3. One unreadable or empty file ends the run.
4. Guilty upgrades are never named.
5. A name on nothing but an alert.
6. The certainty levels don't rank the answers.
7. Then the weaknesses of report 5, above all holding back the guilty deploy.

## Limits

- To find the overlap I read the lists of sources in the team's scripts, nothing else of its tests.
- The new kinds are mine, so they share my idea of how systems fail.
- The steps of missing evidence were tried on outages only. Warehouse cases follow.
- These cases join the exam for the next version, on fresh seeds. The five headings of the grade stay as they are.

## Next

The same steps for warehouse cases, the nine document claims, whether the drawn cause and effect is right, and any new version as soon as it is there.

## Waiting for Priya

Nothing from the examiner.
