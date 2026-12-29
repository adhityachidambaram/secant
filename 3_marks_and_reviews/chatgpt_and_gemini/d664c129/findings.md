# Round 10c (d664c129): the fix of X1 and X3, checked by running, 29 Dec 2026, 07:08 to 07:18 IST. No Make calls.

One commit on 3e80cb5e, 15 lines in agent/graph.py and secant_court/parts.py. Goes onto main 600cdb97 cleanly.

- **X1 fixed as reported.** 116 fresh days, new seeds, two table layouts (repro/x1.py):

| Called fine, HIGH | Main | Round 10 | Round 10c |
|---|---|---|---|
| Exact copies (new ids, new load number, or both), total at least doubled or one region four times | 0 of 24 | 20 of 24 | **0 of 24** |
| Copies with a changed amount (a cent, or 2%), same sizes | 0 of 24 | 24 of 24 | **9 of 24** |
| Part of the rows repeated, total up by less than about 1.7 times | 48 of 48 | 48 of 48 | 48 of 48 |
| Honest odd days (busy, holiday, one-region sale; should be fine) | 4 of 20 | 20 of 20 | 16 of 20 |

  - **X6, MEDIUM, what is left of X1:** a day loaded twice with every amount changed is still called fine, 8 of 8 (main leaves it open). Way out: also compare the rows without the amount column (customer and region), against other days.
  - The part-repeated days are an older gap in every version: the doubt only starts at about 1.7 times the usual total.
- **X3 half fixed.** The headline now says "Not settled." instead of "No active incident". Left over:
  - The rest of the line still says "The alert recovered by itself", which nothing shows, and the false-alarm flag stays on.
  - With X2's incomplete alert the headline still ends in "No active incident; transient signal self-recovered."
- **X2 not touched** (older, in main too).
- **W1 holds:** 1 of 18, no crash. **Enemy cases:** all 53 answers and 90 forms the same as round 10.
- Wrong number in the alert: never closed as fine, as before.

Verdict: better than round 10 and than main on these tests, nothing newly broken. X2, X3's rest and X6 don't have to stop it.
