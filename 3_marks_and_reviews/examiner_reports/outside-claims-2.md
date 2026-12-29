# GPT and Gemini claims on undo.py, trial.py and case.py

Tested 28 December 2026 on main at eca814e and on round 1. Both versions give the same answers.

Every claim was run on hidden cases of the examiner's own, three seeds per kind, each with a control that leaves out only the thing claimed. These cases aim at the claims, so the counts show that a weakness is real. They don't show how often it happens.

**Result:** seven confirmed, one confirmed in part, none disproved.

| # | Claim | Verdict | What happened |
|---|---|---|---|
| 2 | An edit made after the run can be taken as the cause | Confirmed | Sure and wrong in 6 of 6, five of them at HIGH |
| 4 | Two shared words put an unrelated change on the path | Confirmed | Sure and wrong in 3 of 3, at MEDIUM. Control: right in 3 of 3 |
| 7 | Shared words remove the "its data is healthy" veto | Confirmed | Sure and wrong in 3 of 3, at MEDIUM. Control: right in 3 of 3 |
| 6 | Two edits that hide each other are missed | Confirmed, with another trigger | At least one guilty edit cleared in 15 of 15 |
| 3 | Any old, refused or "would have" write counts as a write | Confirmed | Wrong first lead in 9 of 9, at LOW. Control: right in 3 of 3 |
| 1 | A wrong map or clock clears a change with no replay | Confirmed | Guilty change cleared in 6 of 6. Right step named in 3, one step too late in 3, all at MEDIUM |
| 5 | "No other recorded change does" can be untrue | Confirmed for the wording | Untrue in 3 of 3 |
| 8 | Any shared word may link a change to an error | Confirmed in part | Filler words are dropped, ordinary words are not |

## The weakness and the principle

**2. Time of the run.** The time test compares a change with the alert, not with the run that made the number. The fault is wider than the claim: it also happens when the exported query needs no search for "the one that ran". A replay can't correct it, because undoing the late edit does restore the total.
Principle: a cause comes before its effect. A change recorded after the last run that wrote the published number can't have caused that number, however well its undo fits.

**4 and 7. Words as evidence.** Shared words place a change on the path, act as its mechanism, and cancel a veto that was measured. One coincidence is counted several times, and that is enough for MEDIUM.
Principle: words may suggest where to look. They must not outrank a measurement, and one coincidence is one piece of evidence. In claim 7 no wrong answer came out when the true cause was also recorded and shared more words (3 of 3 right).

**6. Edits that hide each other.** The length of the stack is not the trigger: two edits are enough. The first weighing already succeeds, either by restoring the whole table or by undoing one edit together with later edits of the same lines. The search for a pair is then never started. A pair in two different queries was found in 2 of 2 earlier cases.
Principle: restoring a table says where, not why. "Undoing it changes nothing" doesn't clear an edit while another edit can still hide its effect. When later edits go out with the first, the credit belongs to the group.

**3. Writes in logs.** A line counts if it holds a write word and the table's name.
Principle: a write is evidence only if it happened, in the window that matters. A refused, rolled back, planned or long past write is none.

**1. Map and clock.** Both records can be wrong, and either one ends the examination of a change. A clock that is off by a minute is handled well (3 of 3 right).
Principle: a record that contradicts the query text is a conflict to report, not a reason to clear. When the query itself holds the edit, or reads the table, a cheap replay is available and should decide.

**5. The sentence about other changes.** Changes already ruled out are not counted, though the sentence says "recorded".
The larger fault is beside the claim: a single shared word was enough for a MEDIUM answer against a harmless change, also in the 3 of 3 controls without any second change.
Principle: say what was counted, and don't let the lack of rivals turn a hint into a proof.

**8. Which words count.** Ordinary business words count as a link. Being about the same broad topic gives half a point even with no word in common, and half a point is enough to call them tied. Checked directly on seven pairs of sentences, not on whole cases.
Principle: a word is worth as much as it is rare in this project's own records.

## Order by harm

2 first, then 4 and 7 together, then 6, then 3, then 1. Claims 5 and 8 follow from the same fix as 4 and 7.

## Tally of all outside claims so far

32 claims: 17 confirmed, 1 confirmed in part, 10 disproved, 4 unclear.
