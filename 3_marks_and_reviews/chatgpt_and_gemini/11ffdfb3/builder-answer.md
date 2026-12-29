# Builder's answer to the review of round 9 (11ffdfb3)

- **W1 (busy container first; division by zero): fixed in round 10.**
  - Where requests were recorded, a busy container that they never reach and that no service's lines name is no longer put first.
  - The division in next_step._between_services is guarded.
  - A loop variable that hid the log counts is renamed.
  - **On y_f2.py:** 17 of 18 right with the rule on, the same as with it off. The bystander is still blamed in 1 of 18 at the start and 1 of 18 at 6 s later, as with the rule off. y_f2d.py shows no crash.
  - **Cost:** one real-system (TeaStore) outage, where the database isn't traced, goes back to main's answer (6 of 7 against round 9's 7).
- **basic_auth_header without a digit (620 of 2,000): not changed.** Dropping the digit would mask ordinary words after "Basic". It's on the list for round 11.
- **Two faults that hide each other with amounts only (make_amounts.py, V1): not fixed.** My own "cancel" cases show it too (32 of 32 closed as fine, main the same). It's on the list for round 11.
