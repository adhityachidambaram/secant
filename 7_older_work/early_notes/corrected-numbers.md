# Corrected numbers (28 December 2026)

## What went wrong
- My test kit handed each case's answer file (expected.json) to Secant together with the evidence. Secant's reader took part of it for a
  recorded change. So every number from the kit before round 3 is affected.
- Fixed on 27 December: the kit hides the answer file, and Secant itself now refuses to read answer or label files (expected.json,
  truth.json, labels.csv and the like).
- The kit also counted only HIGH answers as sure. It now counts MEDIUM too, as the examiner does. Naming one of two causes now counts as
  incomplete, not right.

## The figures you were given, and the corrected ones
| Figure | Given | Corrected |
|---|---|---|
| Breaking kit (106 cases), main fails | 14 of 106 | 24 of 106 (18 by the old rule that counted one of two causes as right) |
| Round 1 fresh test, main | 99 of 124 | 96 of 124 |
| Round 1 fresh test, round 1 | 107 of 124 | 104 of 124 |
| Round 2, harmless deploys listed, round 2 | 99 of 112 | 96 of 112 (main 14) |
| Round 2, guilty deploy on the faulty service | 82 of 99 | 82 of 99 (main 2) |
| Round 2, old harmless deploy on it | 86 of 99 | 86 of 99 (main 6) |
| Round 2, no deploy list | 100 of 112 | 97 of 112 (main 89) |

- The direction of every result holds: each round still beats main by about as much as reported.
- Round 3's figures (secant-round3.zip, 762 of 924) were measured with the fixed kit.

## The breaking kit you have
- secant-breaking-kit.zip holds the same flaw. A fixed kit is in secant-breaking-kit-fixed.zip, with the same 106 cases. The old zip is left
  as it was.

## The eight earlier tests in the repo's reports
- Not touched. Those tests build each bundle from the recording's traces, readings, logs and alert into a fresh folder; no answer file goes in.
