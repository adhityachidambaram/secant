# Builder's answer to findings.md on a7b515a (round 7)

Answered in round 8 (branch round8, from a7b515a; the zip and its commit are named in ../../secant-l2/CURRENT.md once made). All figures are mine,
not the examiner's. "Fresh" means cases made after the fix from bench seed 9661, used for nothing else.

## U1 (critical). The hidden double fault, when a part loses most of its rows but not all, or had none on one earlier day: fixed
- **Checked:** yes, both shapes, on the desk's make_push.py cases (seed 77101): round 7 closed 12 of 12 of each as fine.
- **Rule (parts.py `parts_disagree`):** the "gone part" test is replaced by a "short part" test. A part counts when it was there on more than half of
  the earlier days (not on every one), and it is short when it has under half of its lowest earlier row count today, none included. Every short part
  goes to the proof check (`_made_up`: another part grew in amount, not in rows, by about as much) and to the second-table check; without proof,
  a short part is a doubt ("can't confirm"), never "all is well".
- **Desk's cases (seen):** cancel_most closed as fine 0 of 12 (was 12), a job named in 11; cancel_selfgap 0 of 12 (was 12), a job named in 11.
- **Fresh (seed 9661, make_push.py):** cancel_most closed 0 of 24 (round 7: 24), a job named in 24; cancel_selfgap 0 of 24 (round 7: 24), named in 24.
  calm and noise_cols closed as fine 48 of 48, as round 7.
- **Honest days:** fresh make_honest.py (seed 9661, 120 days) and the desk's make_claims.py (seed 9661, 144 cases) answer exactly as round 7.
  The older honest sets (seeds 9637, 77101) answer as before.

### Why not turn the whole rule round
I looked at the suggestion: "all is well" at HIGH only when every part was compared and each lies in its own usual range. I kept the narrower rule for now, for three reasons:
- **The cost on healthy days is high where it can be judged at all.** With 3 earlier days, a part's usual range of amounts comes from 3 values, so honest
  sales moves fall outside it often. The examiner already counts 28 of 72 healthy days left open in round 6, and report 10 asks for fewer.
- **The three shapes so far were all row losses.** The short-part test now covers row losses in general (any part that loses more than half its rows,
  with or without gaps), not one shape at a time.
- **What it still can't see:** a fault that changes amounts without losing rows (one part's amounts halved, another's raised to match) on a table with
  fewer than 7 earlier days. The share check catches it from 7 days on. If the desk or the examiner find that shape, turning the rule round for amounts
  is the next step, with its price on healthy days measured first.

## U2 (low). A small part with one row a day, none today, leaves a healthy day open: fixed
- A part that is usually under 2% of the day's rows is not a doubt by itself; it still goes to the proof check.
- **Desk's cases:** rare_part closed as fine 12 of 12 (round 7: 0). **Fresh:** 24 of 24 (round 7: 0).

## U3 (low). The new access words make a harmless change look able to cause a refusal
- **Checked in the code:** yes; "policy", "restrict" and "grant" now count as access changes, so such a change is a possible cause of a refusal.
- **Not changed in round 8.** It is named only at LOW, in 1 of 3 outages in the desk's run, where round 6 named a wrong service. A harmless "log retention
  policy" or "grant badge" change that is the only change near a refusal is a fair lead to check first. I'd rather keep T3's gain (the server's own access change named in 45 of 45).

## Also in round 8 (described in its package)
- Real systems recorded by others (the training thread's notes on TeaStore): a service that came back small after a restart, or a database seen only by its container that was held back, is put first and never sure.
- Report 10, item 2: a rare number the guilty change brought in, repeated by the errors without the setting's name, is named as a lead, never sure.
- Report 10, item 5: an identifier column is never added up as if it were money.
