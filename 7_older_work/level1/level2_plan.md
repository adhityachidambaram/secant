# Secant: Level 2 starting point (checked Dec 25, about 2 AM IST)

## What changed
- Level 1 is in: Unstop mail says Adhitya submitted it on Dec 24 at 10:16 PM IST.
- The team repo's main now holds your laptop rewrite (web console, service, API, docs, own slides and video): 9 commits since Adhitya's Dec 23 merge.
- 3 of those commits came after the 11:59 PM close (12:14, 12:27 and 1:16 AM, Dec 25): two README rewrites and a change titled "Follow a slowdown to its source, and measure everything again".
- GitHub mail: the checks run failed on main for the 12:14 AM commit (and on an earlier 9:29 PM one). I couldn't check the latest commit's run.
- Level 2 dates: "to be confirmed" in the problem statement.

## Update, Dec 25, 8 PM IST: main as it stands now
- Main now ends at your 3:08 PM commit: a React console ("incident command center"), 90 new public failures scored blind, RCAEval results, and a fix that tells a faulty service from the ones waiting on it.
- Checks: no failure mail from GitHub since the 12:14 AM run; your laptop session reports all checks passed. I couldn't open the checks page from here.
- Main's own summary: 617 of 663 right with the ledger, 1 confidently wrong; every HIGH answer right (224 of 224).

## What the merged copy here has that main still lacks
| Item | Why it matters | In main now |
|---|---|---|
| Initial abnormal signal as its own field | FAQ Q59 item 2 | No |
| Justification for the proposed fix | FAQ Q60 item 4 | No (risks, validation, rollback are there) |
| Evidence status: available, unavailable, assumptions, confirmed, cleared | FAQ Q59 item 12 asks for missing evidence and limitations; main lists missing evidence only | Partly |
| Free-text alert as input (--text) | FAQ Q23 | No |
| Read-query count in the usage numbers | FAQ usage declaration | No |
| Waves 8 and 9 (19 more real outages) and their 6 Court fixes, with tests | Held-out evidence; main's Court was rewritten, so these need porting by hand, not copying | No |
| 4-page design document and 21-slide deck on the final merged numbers | Level 1 deliverables | Main has its own slides and design document |

## What main has that the merged copy lacks
- Web service, API and the React console.
- RCAEval external results and 90 blind public failures.
- The team's newest work and history: it is where the team builds.

## Rules check (FAQ)
- Nothing in the FAQ says a submission points to a fixed commit, or bars changes after the Level 1 close.
- Q67: links must keep working through evaluation. Q83: teams going on to Level 2 may refine and extend.
- Risk: if the Level 1 entry is a repo link, evaluators now see post-close commits on main. A tag on the last commit before the close (11:47 PM, Dec 24) would show what existed at the deadline. That's the team's call.

## Level 2 plan (FAQ Q60, 8 items)
1. Build on team main. Port the five small FAQ fields first (initial signal, justification, evidence status, free-text alert, read-query count), then the wave 8 and 9 outages as new held-out tests.
2. Keep main's checks passing on every push.
3. Approval package: check all 8 Q60 items are named fields in the JSON and shown in the HTML, with "not applied" on the fix.
4. Demo for Level 2: remediation and the human gate (approve, reject, send back on the plan hash) on the 5 real outages.
5. Re-run the held-out waves once on the frozen result and publish the first numbers.
