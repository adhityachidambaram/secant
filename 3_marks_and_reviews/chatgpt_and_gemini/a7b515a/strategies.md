# Strategies from ChatGPT and Gemini for round 9

**Unproven advice.** Both read code only and ran nothing. The order and the remarks are the review desk's. Try each on fresh cases, one at a time, and keep it only if it wins there and no healthy or innocent case gets worse.
A = blames the sufferer, B = stops after the first outage, C = trusts a faulty ledger or monitor, D = doesn't say healthy.

## Worth trying, best first
1. **A. Look for the change on connected services too** (ChatGPT 2). where.py `_changes_near`, `look`: also take changes on services that the named one calls or is called by, inside the time window, and only if what they did fits the failures seen.
   Today a change counts only when it names the blamed service or lists it under `reaches`. Risk: an innocent neighbour's change is blamed. Test: move the guilty change one and two calls away, with harmless changes nearer. Keep it at LOW at first.
2. **A. Let the direction of calls decide between two names** (ChatGPT 1, Gemini A2). said.py `listen`, where.py `look`: a log line's blame of another service counts in full only if the requests show that the writer calls it; a service whose new errors only pass on another's failure loses weight.
   Risk: missing spans or calls outside the map. So lower the weight, never set it to zero, and only when there are requests at all. Test: same outage with other wordings, both directions, spans thinned out.
3. **B. Explain, take away, look again** (ChatGPT 3, Gemini B1). where.py `look`: after the first cause, set aside the failed or slow requests that pass through it and what starts there; run the same ranking on what is left, and name a second cause only if the rest still shows its own new failures.
   Today `second` is one place at most, found by fixed shares. Risk: one cascade split in two. Test: two outages overlapping, apart in time, and sharing a service; and single cascades, which must stay one.
4. **A. Who spoke first, but only with a reason** (Gemini A1). where.py `look`: if a service further down the calls showed new trouble earlier than the named one, and has a change or a resource out of range, it comes first. Risk: clocks that differ. Use the order only when the gap is larger than the clock error seen in the requests.
5. **C. Ask whether two witnesses share a source** (ChatGPT 4). observe.py `false_alarm`: agreement counts as proof only when the ledger doesn't come from the report's own jobs or inputs. Partly there already: `repeats_the_report` sees it only on days far from usual. New would be the check through the job map on every day.
6. **C. Weigh an alert by the monitor's own health** (ChatGPT 5, Gemini C2). where.py `_monitor_change`: gaps in the monitor's readings, and requests or logs that contradict it, as well as recorded changes to it. Today only a recorded change to monitoring counts.
7. **D. "Healthy" as an answer that must be earned** (ChatGPT 6). observe.py, court.py: say healthy only when every kind of evidence is there, covers the time of the alert and is within its own past; if a kind is missing, say what is missing. Risk: a badly watched outage called healthy, which is the worst error. Test with healthy folders and with real outages whose telling evidence was removed.

## Not worth it as written
- Gemini C1 (doubt a ledger far from its own past): `ledger_in_doubt` does this already.
- Gemini D1 and D2 (close as fine when no reading moves much): would close real outages that only logs or data show.
- Gemini B2 (`_total_alone`): that function handles data totals, not services. The idea is the same as 3.
