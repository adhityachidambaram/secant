# Audit of Secant: where it stands

Stopped on 28 Dec 2026 at 3:25 PM IST, after about 20 minutes of work. Nothing was run after that.
Version looked at: round 7 (a7b515a: main f62ff8f plus 72 patches).
Nothing in Secant's own code was changed by this task, and nothing was pushed.

## Done
- **Secant's own tests:** main 806 passed, round 7 817 passed, none failed.
- **Core reasoning and file reading:** 21 faults, proven by running, in `register/auditor.md` (A1 to A12, B1 to B9). A1 and B1 are critical.
- **More faults since then:** 8, in `NEW_FAULTS.md` here (S1 to S7, B10).

## Partly done
- **Reading the code:** most of the court, the file reader, the agent, the guardrails and the service. Notes in `AUDIT_NOTES.md`. No drawn map of the modules.
- **Attacks:** hostile files, planted orders, secrets, hostile SQL and forged records were tried. The service (sign-in, uploads, waiting jobs) was read but not attacked. The run with randomly broken files was cut off, so it has no result.
- **Speed and memory:** single measurements only, listed in `AUDIT_NOTES.md`. No full speed report.

## Not started
- Research and dataset registry.
- New run of `docs/benchmarks.md`, its ranges, speed and test coverage, and the README line on containers.
- List of remaining risks.
- The finished audit, security and performance reports, and the pack of 14 reports.

## Careful with
- Every case is made up. It shows that a fault exists, not how often it happens in real outages.
- I haven't checked whether any of these faults was fixed later.
- Faults B1 and A1 matter most: B1 names one guilty change and clears the others, A1 closes a wrong report as fine.
