# Questions and answers

Each answer names the file or table behind it.

## The idea

**What is new here?**
The combination. A repair counts only if it restores an independent ledger, computed on a read-only copy with the platform's own queries; several faults and legitimate changes are told apart; confidence is checked on failures it never saw; a person signs. Each part has a source, listed in [research.md](research.md).

**How is this different from lineage or data observability tools?**
They show what is connected and what looks odd. We test each suspect by taking it out. A change can sit in the right place at the right time and be innocent.

**Isn't "undo it and look" what every engineer does?**
Yes. By hand, for one or two suspects, on a copy they first have to build. Secant does it for every combination that moves the number, and keeps the evidence.

**Why not let a large model do all of it?**
We let small local models try the same incidents: [benchmarks.md](benchmarks.md#language-models). They were often sure and wrong. A larger model may do much better; a recent paper says so for microservices ([2610.35767](https://arxiv.org/abs/2610.35767)). Even then, whoever approves a rollback needs a result they can check, and a model's explanation isn't one.

**Where is the agent, then?**
It plans the reading, chooses which suspects to test and which replays to run, goes back when a check fails (each loop is recorded), and stops at its budget. Its conclusions come from tests, not from a model's text. Every published result was reached without a language model, unless a table says otherwise.

**What do models do here?**
Three things. A model can propose which change belongs to which error, and the Court tests it. A learned model states how likely the answer is. The investigation plans itself: which suspects, which replays, what to check next. The verdict is computed on purpose.

## The result

**Does moving the number back show a cause, or only a correlation?**
It shows that on this copy, for this number, the report without the change equals the independent total, and that no smaller repair does. That is the whole claim; it isn't a proof of causes in general. If two different repairs fit equally well, the answer is "not settled", and the page says what would settle it.

**What if the ledger is wrong?**
Then so are we. Its usual distance from the report is measured on healthy days, and a single bad day in its history is left out. Without a ledger nothing reaches HIGH.

**What if there is no ledger?**
Failed builds and damaged loads are still explained. A changed query stays a lead, because nobody can say which of the two numbers is right. The page then asks the metric's owner exactly that. In the benchmark it still names the cause in 597 of 663 incidents and settles 276 of them. No settled answer is wrong.

**What if the query can't be repeated?**
`now()` is set to the time of the incident. A query with random or outside calls is reported as not tested, and such a case isn't settled.

**Two changes, one legitimate?**
Demo case `peak_and_discount`. Both move the total, and only one repair meets the ledger. In the benchmark's twelve incidents with one wrong unit and one agreed edit, the first version blamed the agreed edit every time, with HIGH confidence. That is why the deciding rule was replaced.

## The numbers

**Who wrote the incidents?**
We did, and the engine too. That is the largest weakness, and it is in the limits. What we did about it: whole failure families are held out from training; the incidents of the final comparison were built after all rules were fixed; 83 shapes retell public outages; the first version is scored on the same folders. The part that reads measurements was tried blind on 250 public failures from RCAEval, in two systems it had never seen, then improved on them, and tried blind again on 90 more: [benchmarks.md](benchmarks.md#data-we-didnt-make). The replay hasn't been tried on outside incidents.

**Is the new version better everywhere?**
No. On the kinds of incident the first version was built with, both do equally well. The gain is in three kinds that were added after the audit: an honest change on the same day, a real project, damage to one kind of row. The table is in [benchmarks.md](benchmarks.md#where-the-difference-comes-from).

**Did you tune on the test set?**
The measuring plan is at the top of [benchmarks.md](benchmarks.md), with its time. Earlier seeds were used to find and fix errors, and are listed as such. When rules changed after a measurement, everything was measured again on incidents nobody had seen. One group isn't a fair test any more, because we knew its texts when the rule for them was written; the page says which, and shows another group for it that we never read.

**Which settled answer was wrong?**
One of 663, and none without a ledger: [benchmarks.md](benchmarks.md#every-wrong-settled-answer). A load had skipped records without an error. The drop stood out only one table further down, and the job that writes that table got the blame at MEDIUM. Three earlier measurements had one each, where a slightly unusual table upstream took the blame for a failure further down. We know the rules behind them and left them, because these cases were found by looking at the final incidents.

**Where does it fail?**
- A failure further down, on a day when something upstream is a little unusual too.
- Two edits by one person to the same job on one day, both able to cause the fault.
- A fault that lay dormant until something else set it off.
- Change and error described in unrelated words, with nothing to replay: 17 of 36 wordings that we never read.
- Anything outside DuckDB's reach.
- A file format nobody prepared for: at its first look at one, the reader got 5 of 148 incidents right. What came of it: [benchmarks.md](benchmarks.md#the-same-incidents-in-other-formats).

## Safety

**Can it break production?**
It has no way to. The warehouse is opened by the database in read-only mode, so a write fails there whatever a tool is called. A stored query runs only if DuckDB's own parser says it is one `SELECT`. In Docker the project is mounted read-only. No route applies a fix. A test compares the whole project folder before and after a run, byte by byte. The rule that tools may only be named `get`, `list`, `fetch`, `read` or `search` comes on top; a name alone would show nothing.

**What about instructions hidden in logs?**
The planner sees handles, not text. The reader has no tools. Text that looks like an order is withheld from the page and listed. The benchmark has a group of 20 attacks.

**Can a person just click approve?**
Not without signing in as an approver, opening the evidence, giving a reason, and doing it on exactly the version that was read.

**Can somebody change the record afterwards?**
Decisions and packages can't be changed through the database's own rules, and each audit line is sealed with the one before. Somebody with the key and the file could. Lines cut from the end aren't noticed.

**Is masked text safe to send to a model?**
Safer, not anonymous. Names are masked, and a person may still be recognised by role or context ([2604.12064](https://arxiv.org/abs/2604.12064)). Without a model nothing leaves the machine.

## Real use

**What if our incident looks different from yours?**
Give Secant the file, the folder or the zip as it is: `python -m agent --bundle PATH --out DIR`. Records are recognised by what they hold. The page lists what was understood, assumed and left out. When much is left out, the answer stays LOW.

**What does a team have to do?**
Write one `secant.yaml` and give read access. [setup.md](setup.md#your-own-project).

**Does it work with Snowflake or BigQuery?**
Not directly. It needs a DuckDB file or an export into one. Queries in another dialect may not replay, and are then reported as not tested.

**How large can it get?**
Measured up to 3.9 million copied rows, and up to 404 models with a quarter of them edited on the same day. The cause was right at HIGH every time, in well under a minute: [benchmarks.md](benchmarks.md#large-platforms). Very large tables are copied with fewer days.

**What does it cost to run?**
No model is needed, so no tokens. Seconds per incident on a laptop.

**What if Secant itself breaks in the middle?**
The answer drops to LOW and says that nothing was tested. A run cut off by a crash is closed as failed.

## The brief

| Rule | Where to look |
|---|---|
| 1 Read-only | `tools/readonly_proxy.py`, `secant_court/sqlguard.py`, `tests/test_readonly.py` |
| 2 Human gate | `service/review.py`, every package says `pending_human_approval` |
| 3 No hard-coding | `tests/test_no_hardcoding.py`; break the demo company in any way you like |
| 4 Evidence | `claims/renderer.py`; open any citation |
| 5 Playbooks | `playbooks/`, [adding_a_failure_class.md](adding_a_failure_class.md) |
| 6 Untrusted data | `dual_llm/`, `guardrails/injection_guard.py` |
| 7 Sensitive data | `guardrails/redactor.py` |
| 8 Honest uncertainty | The part "What is not known" on every page |
| 9 Budget | `config/budgets.yaml`, `usage.json` in every output |
| 10 Reproducible | Same folder, same answer; code hash in every package |
| 11 Licences | `THIRD_PARTY.md`, [research.md](research.md) |
