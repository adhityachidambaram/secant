# Round 2: find the place first, then ask which change could have caused it (written 27 December 2026, before the fresh test is recorded)

## Why
- The examiner's first report: when a bundle holds a list of changes, Secant stops looking at requests and readings and blames a change. On public data, the right service went from 37 of 39 to 0 of 39 with three harmless deploys added. Checked in the code: `where.only_telemetry` turned the service search off whenever there was any change, and the reader turned a bundle of requests into a data incident for the same reason.
- Real companies always have a deploy list, so every round-1 fix only worked on bundles nobody would really hand over.

## Hypothesis 1 (one change)
- **Change:** a bundle of requests or service readings stays a service incident when it also lists changes. The service is located from the evidence first. Then a change counts only if it touched that service in the six hours before the trouble; it is listed beside the place as the likeliest trigger. Changes elsewhere are named and set aside.
- **Proved wrong if, on the fresh test:**
  - with harmless deploys on other services, the right service is named no more often than before the change, or
  - with a deploy on the faulty service shortly before, that deploy is not listed in most cases, or
  - with no changes at all, any case gets worse, or
  - on fresh data-warehouse incidents (`bench.suite`, new seed), right answers fall or sure-and-wrong answers rise.

## The fresh test (recorded after this file is committed)
- New systems: the 16 live scenarios on seeds 30201 to 30203, and the 11 plain faults on seeds 33001 to 33011, damaged as before.
- Each case is then given a change list in three versions, written by `make_cases.py --deploys`:
  - **plain:** no change list (as before);
  - **elsewhere:** three harmless changes (a footer text, a linter upgrade, a log setting) on services that are not at fault, 10 minutes to 3 hours before;
  - **on it:** the same three, plus a change to the faulty service 5 minutes before the fault. The faulty service must be named, and that change listed.
- Healthy systems keep "no cause": a change list must not make a cause appear.
- Data-warehouse guard: `python -m bench.suite build --seed 9201`, scored with round 1's version and with this one.

## What is not fresh
- RCAEval is public data that shaped Secant (RE1 and part of RE2). Its RE3 part was never used, but its systems are the same. It is run only to check that a real format is read, never as proof.
- The 11 published outages named in the examiner's report are not built on, tuned on or rebuilt.

## Added at 19:15 UTC, after examiner report 2 and marks-lost.md, before the fresh recordings were opened

Priya's target is now 100 on the examiner's exam, reached only by being better on unseen cases. The examiner prices the deploy-list problem at
22.7 of 39.9 lost marks: 9.4 where the cause is not in the list, 13.2 where it is. So finding the place is half; picking the right change is the
other half.

### Hypothesis 1b (one more change, judged on its own)
- **Change:** when one change touched the located service in the 30 minutes before its trouble began, that change is named as the cause, with
  the service as the place it shows. Older changes to the service stay listed, not named.
- **Fresh variant added:** `decoy` = the harmless list plus a harmless change to the faulty service four hours before the fault.
- **Proved wrong if:** in `on` the change is named in fewer than 9 of 10 cases; or in `decoy` that change is ever named as the cause; or `plain`
  or `else` lose a right answer.

### Every fresh test from now on
- Each case is scored in four versions: `plain` (no list), `else` (harmless list), `on` (cause is a change to the faulty service), `decoy`.
  A fix counts only if it helps where a list is present.
- run_kit also counts **extra cause named**: a second cause listed in a case with one cause (the examiner found 29 of 130 for round 1; my
  round 1 test did not count it, which is why it missed this).

### Hypothesis 5 (second cause), judged after 1 and 1b
- **Change:** a second cause is listed only with a sign the first cannot explain: its trouble starts on its own (before the first's, or with
  no request through the first), or its failures reach services the first never touches.
- **Proved wrong if:** extra causes on single-cause cases stay above 3 in 100, or complete answers on two-cause cases fall below round 1's.

### Hypothesis 4b (pod names without traces), judged after 1 and 1b
- **Change:** a name shaped like a Kubernetes pod (service, a 8 to 10 character hash, a 5 character suffix) is read as its service even
  when no trace names the service, if two or more pods share that service name or the alert or logs name it.
- **Fresh variant:** pod names in measurements and logs, with traces removed.
- **Proved wrong if:** those cases do not gain, or a service whose real name ends in a word like that is renamed.
