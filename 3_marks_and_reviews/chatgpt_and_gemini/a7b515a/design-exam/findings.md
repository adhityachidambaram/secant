# The design examination of Secant a7b515a (round 7), checked

28 Dec 2026. ChatGPT and Gemini were asked the same two questions, apart, about the maths (repair.py, decide.py, belief.py) and about measurements, benchmark design and safety
(telemetry.py, docs/benchmarks.md, sqlguard.py). 50.71 Make credits. Every point was then tried on the version's own code (repro/). Agreement between the two is no proof; what ran is.

29 points: 17 true (some only in part), 9 wrong, 2 can't tell, 1 a deliberate choice. ChatGPT 11 of 13 true, Gemini 6 of 16.
Most tests use the engine's own functions with made-up totals or readings, so they show what the rule does, not how often it happens. Whole runs are marked as such.

## True, worst first

| Id | Severity | Who | What | What ran | Who fixes |
|---|---|---|---|---|---|
| D1 | high | desk, from ChatGPT F4 | **Two faults that only act together are both cleared.** Worlds keeps a suspect only if undoing it alone moves the total by 1% or 15% of the gap (`_moves`, `self.loud`) | x_masks.py: undoing both closes a 10% gap, each alone moves 0 to 0.9%: no suspect left, both judged "leaves the total". With an innocent change that happens to move 10%, that one is convicted at belief 1.0. From 1.0% each on, the pair is found | gap fixer |
| D2 | high | ChatGPT F1 | **More than three faults can't be found**, and the answer can still read "restored" | x_worlds.py: four equal faults: none found, each at 0.26. 50, 30, 19 and 1: three named, "restored". Four faults beside an innocent change as big as the gap: the innocent one convicted at 0.99, the four cleared | gap fixer |
| D3 | high | ChatGPT F2 | **Faults whose effects don't add up get lost in a crowd.** Above 24 combinations only the best guesses are replayed, and a guess adds up single effects | A pair worth 10% together and 1.2% each: found at 0.94 beside 3 innocent changes, 0.83 beside 6, 0.07 beside 10 (nothing named) | gap fixer |
| D4 | medium | ChatGPT F3 | **A chance fit is taken for proof** when the true cause isn't among the suspects: belief only compares the listed worlds | x_chance.py, exact effects that add up: innocent changes convicted in 1 to 7% of 300 draws with an exact ledger, 5 to 21% with 0.5% ledger noise. **Whole runs (x_unlisted.py): 192 fresh warehouse incidents with the guilty record removed: an innocent change named in 35, always LOW, never higher.** The other tests hold it back | gap fixer: an "outside the list" world |
| D5 | medium | Gemini MA-2, in a worse form | **A measure that was always zero gets an endless ratio** (`rise ... else inf`), and goes to the top | x_part_b.py: disk 0 to 0.000001 on an idle service comes before latency times 6. Whole runs (x_e2e.py): no change in 12 outages with logs and requests, 1 of 12 changed with readings alone (LOW) | builder |
| D6 | medium | ChatGPT A1, A3 | **The largest ratio, across different measures, leads;** and a caller's own processor use at half the rise (in logarithms) takes the blame | CPU 10 to 50 on an idle job beats latency 100 to 300 of the faulty service. Faulty service times 4, its caller's CPU times 2: the caller; times 1.9: the faulty one | builder, network trainer |
| D7 | medium | ChatGPT A6, in part | **A query that draws a sample counts as repeatable** | `USING SAMPLE`, `TABLESAMPLE` are "replayable"; the same query gave 4 different sums in 4 runs. A replay of it proves nothing. The memory and file claims don't hold: 1 GB limit, time limit, outside access off | gap fixer (sqlguard) |
| D8 | medium | ChatGPT A5 | **Raising and lowering a limit count the same.** A change that gives more memory "can cause" a memory error as well as one that takes it away | `fit` is 2 for 8 to 16 GB and for 16 to 8 GB against "memory limit exceeded" | builder (mechanism) |
| D9 | medium | both (F7, FM-01) | **The list of combinations grows with the cube of the suspects and isn't held by the budget.** Gemini said each is replayed; no, about 24 plus one each are | x_speed.py: 100 suspects 6 s, 150 27 s; 240 MB at 150 | gap fixer |
| D10 | low | Gemini MA-1 | A service with short waits that rose a little is put before the slow one | Database times 5, cache times 1.6: the cache leads. The rule is meant for lost packets | builder |
| D11 | low | ChatGPT F4 | The split of the gap is a convention where faults act together, and reads like a measurement | Seen in `attribute` | gap fixer: say "shared" where the parts don't add up |
| D12 | low | ChatGPT A4 | RCAEval's 362 of 375 isn't blind; fresh seeds aren't new kinds of failure | True, and docs/benchmarks.md says so itself. The real systems' 20 of 68, 11 of 41 and 1 of 9 aren't on that page | builder |
| D13 | low | ChatGPT A2 | When every reading stops at once, nothing says so | 12 of 12 whole runs end as inconclusive, LOW: honest, but the silence could be named | builder |
| D14 | low | Gemini ME-1, ME-2, AW-2 | A column really called session_user makes its query "unrepeatable"; negative levels count as no shift; readings are read whole into memory (200,000 rows of 20: about 450 MB with tracing) | x_part_b.py; the second seen in the code | builder, gap fixer |

## Can't tell
- **Strong tests are counted as if independent** (ChatGPT F5, Gemini UC-01): T3, T5 and T8 often look at the same table, and two of them give HIGH. On the team's own incidents settled answers are right more often than stated (416 of 417 against 97.8%), so no harm is seen there; real warehouses would have to show it.

## A deliberate choice
- Gemini UC-02: a language model's reading never lifts an answer above LOW. That is wanted.

## Wrong
- **ChatGPT F6:** takes 62.7% for the list's promise. It is the stated chance of the first name; the list held the cause in 19 of 19 of those answers.
- **Gemini MC-01 (its "critical"):** no underflow to zero. fit(0.05, 0.001) is 0.24, because a second term covers "something else is wrong too".
- **Gemini MC-02:** a ledger 1% off still leaves the cause at 0.94, and the answer reads "partial".
- **Gemini AW-01:** being on the list isn't being blamed; its own example has the ledger against the change. **AW-02:** a failed replay counts for that combination only, and since round 7 reads "says nothing".
- **Gemini ME-01:** an empty repair returns on the function's first line.
- **Gemini AW-1:** 100,000 and 1,000,000 nested brackets are refused in under 0.1 s. **FM-1 (its other "critical"):** `same_meaning` only compares two texts; COPY, ATTACH and a second statement are refused.
- **Gemini UC-1:** an answer from measurements stays at MEDIUM at most.

## Where they disagreed, settled by running
1. **Is the probability sum itself broken?** Gemini: yes, it falls to zero. ChatGPT: no, but it only compares what is listed. ChatGPT is right (D4).
2. **What makes many suspects slow?** Gemini: thousands of replays. ChatGPT: the list itself. ChatGPT is right (D9).
3. **What is weak in the SQL guard?** Gemini: the parser can be flooded. ChatGPT: a list of forbidden words always misses some. Flooding fails; the list does miss sampling (D7).
4. **What is better?** Gemini: a full causal model of the platform, which needs a map nobody has. ChatGPT: search in stages, replay every combination that decides something, and keep a place for "none of these". The runs favour ChatGPT's: D1 to D4 are all search faults.

## Better ways worth trying (ideas, not proven)
- **Start from everything undone, then put changes back one by one** (delta debugging). It finds pairs that only act together and more than three faults, with about as many replays as suspects. Innocent changes that move the total have to be told apart afterwards by the ledger. For D1 to D3.
- **A world called "a cause that isn't listed"**, with a weight that grows with the number of combinations tried. For D4.
- **Compare a measure with the same measure on other services, and give a zero baseline a floor** from the smallest step that measure ever took. For D5, D6.
- **Direction in mechanism.py:** more of a limit relieves "exceeded" errors, less of it causes them. For D8.

## Experiments that could prove Secant wrong
From both: four and more interacting faults; pairs whose joint effect isn't the sum; the guilty record removed (run here, 192 cases, held); a caller's CPU swept across the half; all readings lost at once (run here, held); a sampled query; new systems and new incident families held out whole.
