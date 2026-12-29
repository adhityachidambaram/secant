# Round 1: six fixes, judged on fresh outages (written 27 December 2026, before any fix or fresh recording)

## The fixes (from REPORT.md)
1. **Late alert:** when an alert says when it began, also look back in the readings for an earlier start of the same change, and compare with the time before that.
2. **Busy healthy day:** when the load rises at nearly every service together and no new failures start anywhere, name no one.
3. **Dead or hanging callee:** when an asker's calls to one service time out or fail, and that service's own spans grow far longer or stop, prefer that service over the asker.
4. **Pod names:** read a name like `payments-7f9c6d-12345` as the service `payments`.
5. **Second cause:** when the evidence points at two services that do not call each other, list the second one as another likely cause.
6. **Logs alone:** with no traces and no readings, rank services by the new error lines of their own.

## The fresh test (recorded after this file is committed, never seen by any fix)
- `round1/recordings`: the 16 live scenarios of `record.py` on new systems, seeds 30101 to 30103, plus three more systems (30104 to 30106) of the six scenarios that test fixes 2, 3 and 5: `traffic_surge_only`, `gh_regional_db_timeouts`, `az_scan_then_offline`, `two_faults_at_once`, `second_fault_later`, `rare_failures`.
- `round1/base`: the 11 plain faults of `base.py` on new systems, seeds 32001 to 32011, damaged by `make_cases.py` as in the first kit (this covers fixes 1, 4 and 6).
- Expected answers are written by `make_cases.py` and `check_fair.py` and committed before Secant runs on any of them.
- New rule from this round: two causes at once with only one named is **incomplete**, not a pass.

## How a fix is judged
- Each fix alone on top of the same starting code (main at eca814e plus the cloud commits), then all kept fixes together.
- A fix is kept only if, on the fresh test:
  - the gap it is for gains passes, and
  - no other gap loses a pass, and
  - sure-and-wrong answers do not rise.
- And on the opened tests (the third to eighth and the cloud seventh to ninth, with and without an alert): known kinds right, healthy systems named, and sure-and-wrong answers get no worse.
- A fix that does not help, or does harm, comes out, and the report says so.
- The first kit is opened: it is run again to show whether a gap closed there too, never as proof.
