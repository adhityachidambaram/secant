# Round 3 plan (written 27 December 2026, before its fresh tests are built)

Order, by the examiner's prices and the coordinator's list: false comfort when nothing was compared (counted from report 3), two outages at
once (5.2), the ledger never doubted (3.6), a busy healthy system accused (2.5), thin history (2.0), then the outside claims: shared words
(4, 7, 8), edits that hide each other (6), log lines that are not real writes (3), a wrong map or clock (1).

## Hypothesis 7: no comfort without a comparison
- **Change:** when the alert names its number's column and the table lacks it, there is no number (no stand-in column). A mean, rate or share
  split over several rows of a day is not added up. Report and ledger "agree" only within 5%; a wider tolerance means they cannot be compared.
- **Fresh test:** warehouse incidents on seed 9314 with a ledger, broken days and false alarms, each as built and with the number's column
  renamed so nothing can be compared (make_h7.py).
- **Proved wrong if:** any `renamed` case still ends in "no incident" (false comfort); or any `plain` case changes its answer; or the full
  test suite or the 2,352 older outage cases change.

## Hypothesis 8: fewer healthy days, less certainty (written before its fresh cases were scored)
- **Change:** when a third or more of the earlier days in the range the evidence covers are missing from the statistics of the tables on the
  path, no answer is given at HIGH.
- **Fresh test:** warehouse incidents on seed 9315 with at least six earlier days, as built and with every other earlier day removed from the
  table statistics, the ledger and the run history (make_h8.py).
- **Proved wrong if:** in `thin` a HIGH answer is still wrong; or right answers fall; or any `plain` answer changes, band included.

## Changed order after examiner report 3 (written 20:45 UTC, before round 3's fresh outages were recorded)
Round 2 found the place far more often, but sure-and-wrong answers rose from 11 to 21 of 253, so the score stayed level. My own test showed none
because it counted only HIGH as sure (the examiner counts MEDIUM too) and because every fault started where it showed. Fix 8 is set aside: the
current version was never sure and wrong on thin history in its fresh test, so there was nothing to measure.

### Hypothesis 9: sure only with a reason the trouble started there
- **Change:** a service located by its symptoms is named at LOW. MEDIUM needs a reason of its own: its own error lines that do not quote
  another service, its own work time grown in requests where every service it asks answered well, or a change to it that its own words do not
  contradict.

### Hypothesis 10: a deploy close in time is a suspect, not the cause
- **Change:** a change to the located service is named as the cause only if no error line of that service states another reason, or its words
  agree with them. With several changes in the window, or a change whose time is missing, hours off or a few minutes late, the one whose words
  agree with the service's own error lines is named; the time alone names none.

### Hypothesis 11: one recorded time does not clear a change
- **Change:** a change recorded after its job's last run is no longer ruled out. It is marked as a conflict between records and ranked behind
  suspects without one.

### Hypothesis 12: a faulty monitor
- **Change:** when no service shows trouble and a change to the alerting or monitoring itself came shortly before the alert, that change is
  named at LOW as the likely reason the alert fired.

### The fresh test for all four
- New recordings on seeds 30301 to 30303 and plain faults on 34001 to 34011, each case with the round 2 deploy versions plus: a harmless
  deploy to the faulty service ten minutes before; a harmless and a guilty one together; the guilty one with its time three hours off, missing,
  or three minutes late (make_cases.py --deploys --round3). Live scenarios already include faults that start in one service and show in another.
- **Judged against main (eca814e) and round 2.** "Sure" means MEDIUM or HIGH, as the examiner counts it.
- **Proved wrong if:** sure-and-wrong answers across all versions are not below round 2's and main's; or right answers fall below round 2's
  in the round 2 versions; or the older outage tests or the warehouse guards get worse.

## Added after the first round 3 set was opened (judged only on a second fresh set, round3b: seeds 30401 to 30403 and 35001 to 35011)
- The first set showed a flaw in my kit: Secant could read each case's answer file. Fixed in run_kit.py; every kit number is measured again.
- On that set the new version was sure and wrong 14 times (main 4, round 2 69), all from one shared word between a harmless deploy and the
  service's error lines. Change: one shared word makes only a weak lead (LOW); MEDIUM needs two.
- A service's own error lines now include lines that are at least three times as frequent as before, and a line naming another service counts as
  passed on only when it reads like a call to it (upstream, returned, rpc error and the like).
- A changed alert threshold on a healthy system is a new deploy version (`monitor`).
- **Proved wrong if, on round3b:** sure-and-wrong answers across all versions are not at or below main's; right answers in the round 2 versions
  fall below round 2's; or the older tests count more MEDIUM-or-HIGH wrong answers than round 2 (8 of 2,352).

## Round 3, second part (written before round 4's fresh recordings, seeds 30501 to 30503 and 36001 to 36011, were opened)

### Hypothesis 13: two outages at once
- **Change:** when the evidence cannot choose between two places, the other one is listed as a second cause if it writes at least ten new
  errors of its own, no more than half as many about the named one, and its readings did not move after the named one's without resources of
  its own.
- **Proved wrong if:** two-cause cases do not gain complete answers; or the extra second names in one-cause outages rise by more than 2 in 100.

### Hypothesis 14: a lone harmless deploy is a thing to check, not the cause
- **Change (switch):** a change named only because it was the one change to the service in the half hour before, with nothing said for or
  against it, is listed as the first thing to check, and the service is named.
- **Judged both ways on round 4:** wrongly named harmless deploys in `near`; changes named in `on`; right answers; sure and wrong.

### The fresh test
- The round 3 deploy versions on new recordings, with and without each switch, against main and round 2.

### Hypothesis 15: the ledger can be unfinished (written before seed 9402 was built)
- **Change:** when every job ran, the report's number sits inside the range of its own past days, the ledger sits far outside that range,
  and either the ledger is far from its own past or a log line says finance's number is not finished, the case closes at LOW as "the ledger
  is in doubt", and nothing in the report is blamed.
- **Shaped on seed 9401** (a first version doubted 16 of 168 real faults; the range test replaced a median test there). **Judged on 9402.**
- **Proved wrong if:** real faults lose more than 1 in 100 right answers, or unfinished ledgers gain fewer than half.

#### Result on seed 9402 (324 cases)
| Version | Main | New |
|---|--:|--:|
| Unfinished ledger, a line says so (5 wordings, 2 of them outside Secant's words) | 0 of 24 | 11 of 24 |
| Unfinished ledger, its own past only | 0 of 24 | 20 of 24 |
| Unfinished ledger, both | 0 of 24 | 20 of 24 |
| Real faults, three versions | 252 of 252 | 251 of 252 |
- The two wordings that use none of Secant's words were never caught from the line alone (0 of 10). No answer was sure and wrong in any version.
- The older 478-case warehouse mix (seed 9403): the same answers with and without the change.

### Hypothesis 16: a rebuild counts only when today's data still gives the published number (examiner report 4, weakness 2)
- **Change:** a change recorded after its job's last run is judged by the data only when one version of the query still gives the published
  number from today's data. When neither does, the data has changed since the run (a repair, late rows), and the recorded time stands: ruled out.
- **Test (make_h16.py, seed 9403):** an edit recorded after the run, with the report's input rows repaired since, so that undoing the edit seems
  to fix the number. Guard: make_h11.py's late-recorded guilty edits (the data unchanged).
- **Result:** late edit named 3 of 145 before, 0 after; late-recorded guilty edits 101 of 101 before and after; plain 101 of 101.
- My repair is only an imitation (it scales one input table), so it did not reproduce the examiner's 6 of 6. A third trap showed: when the
  export holds a query fixed after the run, the rebuild uses the fixed query (late_fix: 24 of 36 sure and wrong, in every version). Noted, not
  fixed yet.

### Hypothesis 17: what a change did decides, not shared words (examiner report 4, weakness 1; written before round 4's recordings were opened)
- **Change:** the service's own new errors are read as kinds of failure (bad data, refused, contention, access, slow, connection, resources).
  A change's title is read as what it did. A change is named only when what it did can produce those kinds, it is the only such change near
  the trouble, and it falls within two hours (or its words agree too). A change about looks, records or checks (a dashboard, docs, a log level,
  an alert) cannot make a service fail. Words alone never name a change. MEDIUM needs both the mechanism and the words.
- **Wordings:** make_cases.py --words: guilty changes in other words than the errors, harmless ones that share them, harmless ones that act on
  something else. Written before any run on them.
- **Proved wrong if, on round 4:** guilty changes in other words are named in fewer than 2 of 3, or harmless ones sharing words are named at all
  when sure, or the plain deploy versions lose right answers.

### Hypothesis 14, decided: a lone deploy with silent logs is listed, not named
- On round 3's seen cases (1,054): right answers 876 to 927; guilty changes named fell 64 to 19 in `on`, harmless ones named 54 to 9 in `near`.
  By the examiner's marks (listing earns half when the deploy is guilty, all when harmless) listing is worth more. Judged again on round 4.

### Hypothesis 18: a monitoring change only if it could make this alert fire (examiner report 4, weakness 3)
- **Change:** a monitoring change is named on a healthy system only when it changes when an alert fires (a threshold, a rule, a window) and what
  it changes is about this alert. Opposite added: `monitor_mention`, a change that only mentions monitoring.

### Standing guard set (guard_all.py)
- Every fault fixed so far, each with its opposite; run before every zip; a group that gets worse stops the zip. Baseline: round 3's zip.

## Round 4 (after report 4's marks; judged on round 5's recordings, seeds 30601 to 30603, bases 37001 to 37011)

Shaped on round 4's cases (now seen), judged only on round 5.
- **H19, kept for judging:** the second cause's own recent changes are listed beside it, as the named one's are. Round 4: two-fault cases with
  every cause and its change mentioned 12 to 27 of 45; extra names on one-cause outages unchanged (59 of 958).
- **H20, dropped:** a service whose own work (less its calls) became many times slower is a second cause. With traces nested by time only, the
  calls to untraced stores count as own work: 32 more wrong second names on one-cause outages, and no two-fault gain.
- **H21, dropped:** sure only when a listed change is singled out. Sure answers 355 to 170, but about 110 of those lost were right (the listed
  change was harmless). Not clearly better by the examiner's marks.
- **H22, dropped:** name nothing when no request failed or waited longer. Healthy systems named 19 to 17 of 40, and 9 real faults lost.
- **H23, kept for judging:** a service whose own new errors only say it denied access is doing its job. When exactly one caller is denied by it,
  that caller's key or rights are wrong and the caller is named; when many callers are denied, the server's rules changed and it stays named.
  Round 4: 28 more right (a wrong key with a late alert or sampled traces), none lost. My recordings have no server-side access change, so the
  opposite case is untested.
- **Thin history, measured, nothing changed:** make_h8 on the guard's build (every other earlier day removed): 1 sure and wrong of 258 thin
  cases, 0 of 258 with full history. Too small a signal here to justify lowering every answer on thin history; make_h8 joins the guard set.
