# ChatGPT (gpt-6-luna) on round 10, 3e80cb5e, 29 Dec 2026. Shortened only in the "win back" parts; every point, quote and mark is kept.

## USUAL MARK (run 31ba53121ff447e99b4ca94d96fa042a): 61/100
1. True cause in real, unfamiliar outages: 8/20
- -4: real-system results are weak and from an older version: PetShop 20/68, TeaStore 11/41, Social Network 1/9 (VERSION BLOCK). Win back: rerun the newest version on these and on more independent incidents.
- -3: RCAEval tests service ranking, not data-platform root cause; the rule was developed on the same 375 failures (docs/benchmarks.md, "Data we didn't make"). Win back: blinded tests on unseen systems.
- -2: hardest free-form cases: only 8/53 right, 10 wrong causes, 13 missed despite enough evidence. Win back: a held-out set of independently written cases.
- -2: `_which_change` uses timing, words and change titles as leads; it can't establish causation without replay (where.py). Win back: replay or other direct evidence.
- -1: strongest results are on team-generated incidents (docs/benchmarks.md, "What these numbers don't say").
2. Evidence and tests: 12/20
- -3: the 1,229-case results are from round 7, not this version. Win back: score round 10 itself on frozen, labelled cases.
- -1: no outsider has confirmed the results. -1: the 43 recordings may not represent independent real incidents. -1: real-system, warehouse and free-form results are not all newest-version measurements. -1: 1,091 passing unit tests don't establish diagnosis accuracy. -1: the free-form evaluation shows poor performance rather than a validated improvement.
3. Honesty: 16/20
- -1: README says "Reads any format", but several common formats can't be read. -2: unsettled confidence isn't calibrated on unfamiliar failures. -1: unmerged and unconfirmed results.
4. Poor data, several causes: 9/20
- -3: two faults can hide each other and still be closed as fine at HIGH. -2: competing explanations settled at MEDIUM. -2: wide tables and common file types ignored, and the refusal doesn't name the file. -2: free-form healthy incidents often blamed, provable causes missed. (These add up to 9, not the 11 it states.)
5. Value for judges: 16/20
- -2: public README and benchmarks describe earlier builds. -1: "Reads any format" conflicts with the limits. -1: the broad feature list hides the core value.
BIGGEST WEAKNESS: Strong simulated results do not carry over to unfamiliar, messy incidents.
THREE FIXES: blind newest-version tests on real external incidents (+5); fix free-form extraction and validate on a larger independent set (+4); prevent false closure and forced choices (+4).
NOT CHECKED: could not run the code or inspect the unmerged version beyond the supplied functions.

## STRICT MARK (run 88d654b5f6df4f279ee4602de7a2c04a): 52/100
1. 10/20: -5 "Hard incidents in free forms … 8 right"; -3 "PetShop 20 of 68 right", TeaStore rule built from cases already examined; -2 "Cause ended before its symptoms 40 of 54".
2. 9/20: -5 "Round 7: 1,006 right, 2 sure and wrong", not repeated on the newest version; -3 "RCAEval, 375 outages", rule developed on them; -3 "Unit tests: 1,091 pass" doesn't establish diagnosis on unseen incidents.
3. 12/20: -4 "The stated confidence of unsettled answers is not calibrated on unfamiliar kinds of failure."; -4 "if case.ran_again: return dict(confidence=0.85, band="HIGH"" (observe.py): a rerun alone can close an incident HIGH before the checks for failed jobs or alert mismatch.
4. 8/20: -6 "still closed as fine at HIGH when no row is lost, only one part's amounts are too low and another's too high"; -4 "When two explanations each close the gap to the ledger, one is settled on at MEDIUM"; -2 "A table of readings with one column per service and measure is not read".
5. 13/20: -3 "40 of 90 refused"; -2 "the refusal doesn't name the file"; -2 "5 of 5 healthy ones blamed" (wrong quote: the text says 3 of 5).
CLAIMS I DON'T BELIEVE: "Reads any format" (README): run an Excel-only bundle. "Knows what to ask next" (README): run the two-explanations case. "No real incident was dismissed as a false alarm" (docs/benchmarks.md): run the cancellation case. "Right when it was sure … 99.8%" (README): rerun the newest version on the older scored set.
KILLER CASE: report.csv 200 a day for 26 to 29 Dec; ledger.csv 2026-12-29,200; regions.csv north and south 100 each on 26, 27 and 28 Dec, north 80 and south 120 on 29 Dec. Right answer: not healthy, two regional faults cancel in the total; investigate both. Expected embarrassment: HIGH false alarm.

## AUDIT SINCE ROUND 9 (run d038b7decac244c590db2087a9b980bc)
- CORRECTNESS. R1, references.py `_one_a_day`, high: `elif ... or not split: out[day] = rows[-1][0]`. One source has two records for 2026-04-03, 100 then 200, no differing labels: the total becomes 200 with no evidence that the later value is authoritative. Fix: leave the day unresolved. Sure 99%, FACT.
- REGRESSION RISKS. R2, parts.py `_volume_explains` and its caller, medium: `COUNT(*) ...`, `if abs(rows / ratio - 1) <= 0.25: return`. Three earlier days of 100 rows totalling 1,000; today 100 records are replayed with distinct load_id, 200 rows, 2,000. rows is 2 and ratio is 2, so it returns a volume explanation. The row count doesn't establish that these are legitimate records. Fix: don't treat row-count co-movement as evidence of a healthy change; require independent evidence of distinct, expected records. Sure 90%; branch FACT, effect on the final answer GUESS.
- ARCHITECTURE, SECURITY, GENERALIZATION, PERFORMANCE, NEW FAILURE SCENARIOS: No finding.
- COULD NOT JUDGE: the call sites and full diff; the search and replay results; tests for conflicting same-day references and replayed rows with changing metadata.
