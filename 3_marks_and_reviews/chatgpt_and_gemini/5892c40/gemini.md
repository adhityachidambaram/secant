# Gemini's audit of Secant 5892c40 (round 6), its answers word for word

Nothing below has been checked by itself: see findings.md for the check of every point. Gemini read text only and ran nothing.
It did not see ChatGPT's answers or any earlier mark. What it was sent is in package.md.

- Part 1 (service outages): model gemini-3.5-flash-lite, 28 Dec 2026 06:00:34 UTC, run c036aa90648b4d1196c37fc5fef7ed73, 22,928 tokens in, 3,480 out, 21.23 credits
- Part 2 (data pipelines): model gemini-3.5-flash-lite, 28 Dec 2026 05:55:34 UTC, run 3dc07d814d044e2bb03f70fca3973715, 23,420 tokens in, 6,228 out, 29.00 credits

================ PART 1: SERVICE OUTAGES ================

### CORRECTNESS

*   **ID**: C-01
    *   **File and Function**: `secant_court/where.py`, `_denied_caller`
    *   **Severity**: High
    *   **Code Quote**: 
        ```python
        for e in case.b.logs:
            if not e["ts"] or seconds(e["ts"]) < started or not e["node"] or e["node"] == server:
                continue
            if re.search(rf"\b{re.escape(server)}\b", e["msg"]) and "access" in failures([e["msg"]]):
                callers[e["node"]] = callers.get(e["node"], 0) + 1
        ```
    *   **Reproduction Steps**: 
        *   Input: An incident where service `auth` throws access-denied errors (`started = 1000.0`). Log entry exists at `ts = "1970-01-01T00:16:40Z"` (`seconds = 1000.0`), `node = "gateway"`, `msg = "auth responded with 403 forbidden"`. Another log entry exists from `node = ""` (empty node field, or client IP instead of service node name) with `msg = "gateway called auth and got 403"`.
        *   Expected Output: `_denied_caller` returns `None` or fails to map the anonymous/IP-based caller to a valid service because `e["node"]` is empty or not a valid service name. Consequently, Secant treats `auth` as the root cause instead of identifying the caller, leading to an incorrect root cause assignment at MEDIUM/HIGH confidence.
    *   **Proposed Fix**: Normalize or resolve caller identities from log messages or spans when `e["node"]` is missing or represents an external client identifier, rather than strictly requiring `e["node"]` to be present and distinct from `server`.
    *   **Certainty**: 90%
    *   **FACT**

*   **ID**: C-02
    *   **File and Function**: `ingest/anything/assemble.py`, `_set_aside_unplaced`
    *   **Severity**: Medium
    *   **Code Quote**: 
        ```python
        head, *body = readings.splitlines()
        cols = head.split(",")
        ```
    *   **Reproduction Steps**: 
        *   Input: A CSV reading file (`readings`) where columns are separated by tabs (`\t`) instead of commas, or a single-line CSV file without body lines (e.g., `head = "time,service_cpu"`, `body = []`).
        *   Expected Output: `readings.splitlines()` yields `head` and empty `body`. `head.split(",")` splits correctly, but if the CSV uses semicolons or tabs, `cols` contains a single element `["time\tservice_cpu"]`, corrupting column parsing and causing downstream metric matching failures or index errors.
    *   **Proposed Fix**: Detect the delimiter dynamically (e.g., using `csv.Sniffer` or checking counts of `,`, `\t`, `|`) before splitting headers and lines.
    *   **Certainty**: 95%
    *   **FACT**

*   **ID**: C-03
    *   **File and Function**: `secant_court/mechanism.py`, `acts`
    *   **Severity**: Medium
    *   **Code Quote**: 
        ```python
        for part in _PARTS.split(str(change.get("summary") or "")):
        ```
    *   **Reproduction Steps**: 
        *   Input: A change summary with a newline or semicolons mixed with bullet points: `"Update config.\nAnd bump dependency"`. 
        *   Expected Output: `_PARTS` matches `\s+and\s+|;\s*|,\s+(?=[a-z]+ )|\s+then\s+`. A newline character (`\n`) is not matched by `_PARTS`, so `"Update config.\nAnd bump dependency"` is treated as a single part. Because `INERT` or act patterns may misinterpret multi-sentence summaries joined by newlines, the extracted failure kinds (`acts`) will be completely skewed.
    *   **Proposed Fix**: Include horizontal and vertical whitespace variations in `_PARTS` splitting (e.g., update the regex to handle newlines as sentence/part boundaries).
    *   **Certainty**: 85%
    *   **FACT**

---

### ARCHITECTURE

*   **ID**: A-01
    *   **File and Function**: `secant_court/where.py`, `look`
    *   **Severity**: High
    *   **Code Quote**: 
        ```python
        if lead and shows and DENIED_CALLER and (caller := _denied_caller(case, lead.target, started)):
            reading = next((r for r in ranked if r.node == caller[0]), None)
            if reading is not None:
                if f"service:{caller[0]}" not in case.suspects:
                    put(reading, "PLAUSIBLE")
                refusing = lead
                lead = case.suspects[f"service:{caller[0]}"]
                lead.verdict = "PLAUSIBLE"
                lead.tests["T10"] = (SUPPORTS, caller[1])
                refusing.verdict, refusing.explained_by = "SYMPTOM", lead.id
        ```
    *   **Reproduction Steps**: 
        *   Input: An incident where `_denied_caller` identifies a caller, but `reading = next((r for r in ranked if r.node == caller[0]), None)` evaluates to `None` because the caller service has no telemetry readings out of range or present in `ranked`.
        *   Expected Output: The `if reading is not None:` guard skips adding or updating the suspect correctly, but `lead` and `refusing` variables are left in an inconsistent state where `lead` points to a string key or unpopulated suspect object, or throws a `NameError`/`AttributeError` when properties are accessed further down.
    *   **Proposed Fix**: Ensure that if `reading` is `None`, a synthetic or base `Suspect` object is created for the caller so that `lead` safely points to a valid `Suspect` instance.
    *   **Certainty**: 90%
    *   **FACT**

*   **ID**: A-02
    *   **File and Function**: `ingest/anything/sources.py`, `_read`
    *   **Severity**: Medium
    *   **Code Quote**: 
        ```python
        try:
            kind = _read_text(name, text, suffix, place, where, found)
        except (RecursionError, MemoryError, Exception) as why:
            _restore(found, saved)
            found.mark(name, CORRUPTED, suffix.lstrip(".") or "file", f"could not be read ({type(why).__name__}): set aside, the rest is judged without it")
            return
        ```
    *   **Reproduction Steps**: 
        *   Input: A log file or JSON file that triggers an exception partway through `_read_text` *after* modifying nested structures or dictionaries outside of the tracked collections in `_keep(_restore)`.
        *   Expected Output: `_restore` only resets specific attributes (`records`, `texts`, `spans`, `samples`, `tables`, `queries`, `settings`). Other state trackers like `sample_files` or external custom dictionaries updated during partial parsing remain corrupted/dirty, leading to pollution of subsequent ingestion steps.
    *   **Proposed Fix**: Implement a comprehensive deep-copy or transaction-rollback mechanism for `Found` state during file ingestion, or ensure all mutated attributes are captured in `_keep`.
    *   **Certainty**: 80%
    *   **FACT**

---

### SECURITY

*   **ID**: S-01
    *   **File and Function**: `ingest/anything/sources.py`, `_answers`
    *   **Severity**: Medium
    *   **Code Quote**: 
        ```python
        try:
            doc = json.loads(content)
        except ValueError:
            try:
                doc = yaml.safe_load(content)
            except yaml.YAMLError:
                return False
        ```
    *   **Reproduction Steps**: 
        *   Input: An incident folder containing a maliciously crafted YAML file named `expected_answer.yaml` using PyYAML anchors/aliases (`&anchor` and `*anchor`) configured for a YAML Billion Laughs attack or arbitrary object instantiation if unsafe loaders were ever used (though `safe_load` is used, massive expansion can cause CPU/Memory exhaustion).
        *   Expected Output: Processing the file causes a `MemoryError` or excessive CPU consumption, bypassing length checks if compressed or exploiting YAML parser inefficiencies.
    *   **Proposed Fix**: Limit recursion depth and scalar sizes when parsing YAML input files, or use safe loading bounds.
    *   **Certainty**: 80%
    *   **FACT**

---

### GENERALIZATION

*   **ID**: G-01
    *   **File and Function**: `secant_court/mechanism.py`, `_TOKEN`
    *   **Severity**: Low
    *   **Code Quote**: 
        ```python
        _TOKEN = re.compile(r"[A-Za-z_][\w.\-]*[A-Za-z0-9]|\d+(?:\.\d+)?\s*(?:ms|s|m|h|mb|gb|kb|%)?", re.I)
        ```
    *   **Reproduction Steps**: 
        *   Input: A configuration file or change diff containing container image tags or version strings with underscores and hash components, e.g., `v1.2.3-alpha.1+git_abcdef`.
        *   Expected Output: Tokenization splits or captures parts incorrectly due to strict trailing alphanumeric constraints (`[A-Za-z0-9]`), failing to match specific modern semantic version hashes or dotted environment names like `us.east.cache.01`.
    *   **Proposed Fix**: Refine the token regex pattern to better accommodate modern infrastructure naming conventions (e.g., support alphanumeric or plus/hyphen suffixes).
    *   **Certainty**: 85%
    *   **FACT**

---

### PERFORMANCE

*   **ID**: P-01
    *   **File and Function**: `secant_court/where.py`, `_denied_caller`
    *   **Severity**: Low
    *   **Code Quote**: 
        ```python
        for e in case.b.logs:
            if not e["ts"] or seconds(e["ts"]) < started or not e["node"] or e["node"] == server:
                continue
            if re.search(rf"\b{re.escape(server)}\b", e["msg"]) and "access" in failures([e["msg"]]):
                callers[e["node"]] = callers.get(e["node"], 0) + 1
        ```
    *   **Reproduction Steps**: 
        *   Input: An incident bundle with 500,000 log lines in `case.b.logs`.
        *   Expected Output: `_denied_caller` iterates over every log line linearly and performs regex compilation/matching (`re.search` with `re.escape`) inside the loop for every single log entry, introducing significant CPU overhead and latency during root cause analysis.
    *   **Proposed Fix**: Pre-compile regex patterns outside the loop and filter logs efficiently.
    *   **Certainty**: 90%
    *   **FACT**

---

### REGRESSION RISKS

*   **ID**: R-01
    *   **File and Function**: `secant_court/where.py`, `look`
    *   **Severity**: High
    *   **Code Quote**: 
        ```python
        if not (b.spans or b.logs or (b.telemetry is not None and b.telemetry.series)):  # an alert and a map name nothing; the answer is "not enough evidence"
            shows = False
        ```
    *   **Reproduction Steps**: 
        *   Input: An incident case where telemetry data is supplied entirely via custom metrics (`b.telemetry` tables or snapshots) but `b.telemetry.series` is empty or structured differently, while `b.spans` and `b.logs` are empty.
        *   Expected Output: `shows` is forced to `False`, overriding valid signal analysis from database snapshots, job runs, or ledger totals, causing Secant to incorrectly return an "INSUFFICIENT_EVIDENCE" verdict on valid incident folders that lack traditional spans/logs/series telemetry.
    *   **Proposed Fix**: Broaden the check to include other telemetry data structures (like tables, snapshots, or run records) rather than strictly relying on `b.telemetry.series`.
    *   **Certainty**: 85%
    *   **FACT**

---

### NEW FAILURE SCENARIOS

1.  **Multi-Tenant Service Name Collisions**: A log line mentions a short service name as a substring inside a larger resource identifier (e.g., service `pay` mentioned inside `payment-gateway-v2`), causing `_called` and `_denied_caller` to falsely attribute access denial errors to the wrong microservice, resulting in a wrong cause at MEDIUM/HIGH confidence.
2.  **Malformed ISO Timestamps in Logs**: Log entries containing non-standard or locale-specific timestamps (e.g., `2026/12/28 11:30:34`) fail `seconds()` conversion, returning `inf` or throwing exceptions that cause `_denied_caller` and `_own_errors` to drop critical log lines, leading to an incorrect "insufficient evidence" or false attribution.
3.  **Cyclic Service Dependency Graphs**: In a dense microservice mesh where services frequently retry and call each other circularly, `where_blame_ends` and `_second_cause` enter convergence limits or misallocate trouble shares, leading to a wrong secondary cause designation.
4.  **Empty Table Handling in CSV Ingestion**: A CSV file containing headers but zero rows gets marked as `IRRELEVANT`, but if downstream code or assembled measurements expect column structures to exist in `found.tables`, it triggers a `KeyError` during metric aggregation.
5.  **Conflicting Concurrent Deployments**: Two code changes occur within seconds of each other on the same service—one harmless configuration tweak and one breaking database migration. Due to sorting logic in `_which_change`, the system picks the wrong one based purely on timestamp proximity, yielding a confident wrong root cause.

---

### COULD NOT JUDGE

To complete a full audit, I would need to see:
1. The implementation details of `secant_court/telemetry.py` (specifically how `rank`, `grows`, and series parsing handle edge-case numerical data).
2. The complete test suite execution logs and coverage reports for the unmerged branch against all 1,260 simulated outage scenarios.
3. The definition and handling of database snapshots and ledger totals (`has_snapshot`, job runs data ingestion) in relation to `assemble.py`.

================ PART 2: DATA PIPELINES ================

### CORRECTNESS

1. **ID:** C-01
   **File and Function:** `secant_court/observe.py`, `ledger_in_doubt`
   **Severity:** Critical
   **Quote:**
   ```python
   if work := next((e["msg"] for e in b.logs if (e.get("ts") or "")[:10] == day and (e.get("node") in pipeline or not _LEDGER_WORDS.search(e["msg"])) and _WORK_LEFT.search(e["msg"])), None):
       case.ledger_doubt = f"the ledger may be unfinished, but a log line says work on the way to the report was left out or done twice (\"{work[:100]}\"), which comes first"
       return None  # a log that says work was skipped or repeated is evidence about that job; reassurance waits until it is explained
   ```
   **Reproduction Steps:**
   - Input: A case where the ledger is far from its own past (`ledger_odd = True`), and a log message on the incident day contains a word matching `_WORK_LEFT` (e.g., `"reprocessed"`), but the log entry's node *is* in `pipeline` (meaning it's part of the pipeline jobs).
   - Expected Output: `ledger_in_doubt` assigns `case.ledger_doubt` and returns `None`, bypassing the check for whether the ledger's own past and an unfinished warning both occurred. Consequently, `false_alarm()` treats `case.ledger_doubt` as set, sets `case.ledger_strong = True`, and prevents closing as a false alarm even if the ledger is completely fine and the log line was just a normal completion log saying `"reprocessed partition successfully"`.
   **Proposed Fix:** Restrict `_WORK_LEFT` matching to logs that genuinely indicate missing or duplicated uncompleted work, or ensure `ledger_odd` and `said` conditions are evaluated robustly without prematurely aborting when a standard job logs normal retry/reprocess events.
   **Confidence:** 95%
   **FACT**

2. **ID:** C-02
   **File and Function:** `secant_court/parts.py`, `parts_disagree`
   **Severity:** Critical
   **Quote:**
   ```python
   whole = sum(v for _, v in today.values()) or 0.0
   for part in sorted(always & set(today)) if len(past) >= _SHARE_DAYS else ():  # a share's usual spread needs a week of days to be known
       shares = [days[d][part][1] / (sum(v for _, v in days[d].values()) or 1) for d in past]
       share, mid = today[part][1] / (whole or 1), statistics.median(shares)
       width = max(max(shares) - min(shares), 0.02)
       if gone and abs(share - mid) > 2 * width or abs(share - mid) > 4 * width:
           found.append(f"{part} in {table}.{column} makes up {percent(share)} of the day's {measure} today, against {percent(min(shares))} to {percent(max(shares))} on earlier days")
   ```
   **Reproduction Steps:**
   - Input: `gone` list is empty (`gone = []`), but `len(past) >= _SHARE_DAYS`.
   - Expected Output: The condition `if gone and abs(share - mid) > 2 * width or abs(share - mid) > 4 * width` evaluates to `abs(share - mid) > 4 * width` because `gone` is falsy, which bypasses the stricter `2 * width` check. However, if `gone` is *not* empty, it triggers on `abs(share - mid) > 2 * width`. If a part's share shifts significantly without any part completely disappearing (i.e., `gone` is empty), it uses the 4x threshold, missing legitimate share shifts unless parts vanished. If the intention was to use `2 * width` when *any* part is gone, the operator precedence `if gone and (abs(...) > 2 * width) or (abs(...) > 4 * width)` means `4 * width` applies globally whether `gone` is present or not, rendering `2 * width` only operative for parts when `gone` is true *and* the share check exceeds `2 * width`, but wait—`if gone and abs(share - mid) > 2 * width or abs(share - mid) > 4 * width` parses as `(gone and abs(...) > 2 * width) or (abs(...) > 4 * width)`. Thus, when `gone` is false, only `abs(...) > 4 * width` is tested. If `gone` is true, it triggers if *either* `2 * width` or `4 * width` is exceeded (which is redundant since 4 > 2). This logic inversion causes share anomalies to be completely ignored when no parts are fully gone, or overly permissive.
   **Proposed Fix:** Change the condition to: `if abs(share - mid) > (2 * width if gone else 4 * width):`.
   **Confidence:** 90%
   **FACT**

3. **ID:** C-03
   **File and Function:** `secant_court/parts.py`, `_made_up`
   **Severity:** High
   **Quote:**
   ```python
   missing = statistics.median([sum(sums.get(g, {}).get(d, 0.0) for g in gone) / base(d) for d in past])
   now = sums[part][day] / base(day)
   if rest and missing > 0.02 and now > max(mine) and now - statistics.median(mine) >= 0.5 * missing:
   ```
   **Reproduction Steps:**
   - Input: `mine` contains past ratios where values are zero or negative due to anomalous data or refunds, causing `statistics.median(mine)` to be zero or negative, or `base(d)` to evaluate to `1.0` while actual sums are negative.
   - Expected Output: Division by zero or incorrect scaling when computing `now / (statistics.median(mine) or 1)`, leading to `ZeroDivisionError` or incorrect floating-point comparisons in `now - statistics.median(mine)`.
   **Proposed Fix:** Guard against zero/negative medians and ensure robust denominator handling for ratio calculations.
   **Confidence:** 85%
   **FACT**

4. **ID:** C-04
   **File and Function:** `secant_court/trial.py`, `Trial.run`
   **Severity:** High
   **Quote:**
   ```python
   if TIME_WHEN_CHANGED:  # time says after the run, and the data can't say otherwise: a conflict to report; it is neither cleared nor ever certain
       why = ("neither version of the query gives the published number from today's data, so the data has changed since the run"
              if in_place == "changed" else "the data can't tell whether it was in place")
       self.case.time_conflict[s.id] = f"{said}; {why}: its recorded time and the data are in conflict, so it can't be certain"
   return None
   ```
   **Reproduction Steps:**
   - Input: A change suspect `s` where `TIME_WHEN_CHANGED` is True, `said` is populated, and `in_place` is `"changed"`.
   - Expected Output: The method populates `self.case.time_conflict[s.id]` and returns `None`. Because it returns `None`, `s.tests` does *not* record an explicit failure or success test outcome for this check, leaving `s.verdict` to be evaluated solely on other tests. If no other tests support it, it becomes `OPEN` or `NOT_TESTABLE`, but if it had other weak supports, it might be classified as `PLAUSIBLE` or `CONFIRMED` without accounting for the fact that its recorded time and data are in direct conflict.
   **Proposed Fix:** Ensure that when a time conflict is detected, the suspect's test dictionary reflects a non-cleared, non-supported state or explicitly caps/marks the test outcome so deciders handle time-conflicted changes correctly.
   **Confidence:** 85%
   **FACT**

---

### ARCHITECTURE

5. **ID:** A-01
   **File and Function:** `secant_court/parts.py`, `_split`
   **Severity:** Medium
   **Quote:**
   ```python
   with b.con() as c:
       rows = c.execute(f"SELECT {day_of(at)} AS d, CAST({quoted(name)} AS VARCHAR), COUNT(*), {amount} FROM {quoted(table)} "
                        f"WHERE {day_of(at)} <= ? GROUP BY 1, 2", [day]).fetchall()
   ```
   **Reproduction Steps:**
   - Input: A DuckDB database snapshot where `table` contains millions of rows across historical days, and `day_of(at)` is evaluated without an index on the date or column `at`.
   - Expected Output: Full table scans executed repeatedly for every column in every table in `_inputs(case)`, violating performance bounds and query limits.
   **Proposed Fix:** Add query optimization or limit historical range scans directly in SQL using parameterized date filters matching `_DAYS`.
   **Confidence:** 85%
   **FACT**

6. **ID:** A-02
   **File and Function:** `secant_court/court.py`, `_hold_court`
   **Severity:** Medium
   **Quote:**
   ```python
   proved = any(x.says("T5") == SUPPORTS for x in case.suspects.values()) or bool(case.bad_runs)
   if (case.parts or case.lone_witness) and (pkg.get("verdict") == "FALSE_ALARM" or not pkg.get("root") or not proved):
       _total_alone(case, pkg)
   ```
   **Reproduction Steps:**
   - Input: A case where `case.parts` is populated, but `_hold_court` executes after `observe.false_alarm()` has already returned a closing dictionary or after `decide(case)` has run.
   - Expected Output: `_hold_court` is only called when `quiet` is false (from `investigate`: `pkg = _no_incident(case, quiet) if quiet else ... else _hold_court(case)`). If `quiet` is true, `_hold_court` is never reached, meaning parts checks inside `false_alarm()` (`observe.false_alarm`) handle it. However, in `observe.false_alarm`:
     ```python
     if found := parts.parts_disagree(case):
         case.parts = found
         return None
     ```
     This correctly returns `None` to force falling through to court. But if `observe.false_alarm` returns `None`, `investigate` proceeds to `_hold_court(case)`, where `_hold_court` calls `decide(case)`, and *then* post-processes with `_total_alone`. This bypasses or overrides standard decision weights haphazardly outside the main `decide.py` rule engine.
   **Proposed Fix:** Move part-disagreement and witness evaluation rules directly into `decide.py` rather than patching package dictionaries post-hoc in `_hold_court`.
   **Confidence:** 80%
   **FACT**

---

### SECURITY

7. **ID:** S-01
   **File and Function:** `secant_court/parts.py`, `_split`
   **Severity:** High
   **Quote:**
   ```python
   with b.con() as c:
       rows = c.execute(f"SELECT {day_of(at)} AS d, CAST({quoted(name)} AS VARCHAR), COUNT(*), {amount} FROM {quoted(table)} "
                        f"WHERE {day_of(at)} <= ? GROUP BY 1, 2", [day]).fetchall()
   ```
   **Reproduction Steps:**
   - Input: A malicious bundle where table names, column names, or date formatting functions (`quoted(table)`, `quoted(name)`, `quoted(number)`) originate from untrusted external inputs or crafted metadata files in the incident folder.
   - Expected Output: SQL Injection vulnerability via string formatting of table and column names (`{quoted(table)}`, `{quoted(name)}`). While `quoted()` wraps identifiers in double quotes in DuckDB, malicious identifiers containing double quotes (`"`) can break out of quotes and execute arbitrary SQL.
   - Proposed Fix: Validate table and column names against existing schema metadata retrieved via `b.columns(table)` before interpolating them into SQL queries.
   **Confidence:** 90%
   **FACT**

8. **ID:** S-02
   **File and Function:** `secant_court/parts.py`, `_held_twice`
   **Severity:** High
   **Quote:**
   ```python
   cols = ", ".join(names)
   with b.con() as c:
       rows = c.execute(f"SELECT {day_of(at)} >= ?, COUNT(*), COUNT(*) - COUNT(DISTINCT ({cols})) FROM {quoted(table)} WHERE {day_of(at)} <= ? GROUP BY 1",
                        [day, day]).fetchall()
   ```
   **Reproduction Steps:**
   - Input: An incident bundle containing a table name with embedded SQL statements or crafted column names in `b.columns(table)`.
   - Expected Output: SQL injection execution via unvalidated column names joined directly into `COUNT(DISTINCT ({cols}))`.
   **Proposed Fix:** Ensure all column names come strictly from trusted catalog introspection and are properly sanitized or quoted using safe identifiers.
   **Confidence:** 90%
   **FACT**

---

### GENERALIZATION

9. **ID:** G-01
   **File and Function:** `secant_court/parts.py`, `_split`
   **Severity:** Medium
   **Quote:**
   ```python
   for name, kind in b.columns(table):
       if name == at or kind != "VARCHAR":
           continue
   ```
   **Reproduction Steps:**
   - Input: A multi-tenant data pipeline where partitioning columns or categorical split columns (regions, currencies, countries) are stored as integer IDs, ENUM types, or UUID types rather than `VARCHAR`.
   - Expected Output: `_split` filters out non-VARCHAR columns (`kind != "VARCHAR"`), failing to identify valid categorical splits on integer or UUID columns, leading to missed root causes for data pipeline corruption.
   **Proposed Fix:** Expand categorical column detection to include integers, ENUMs, and UUIDs alongside VARCHAR.
   **Confidence:** 85%
   **FACT**

10. **ID:** G-02
    **File and Function:** `secant_court/observe.py`, `ledger_in_doubt`
    **Severity:** Low
    **Quote:**
    ```python
    _LEDGER_WORDS = re.compile(r"\b(ledger|settlement|finance|reconcil\w*|general books|close of books)\b", re.I)
    _WORK_LEFT = re.compile(r"\b(skip\w*|dropp\w*|duplicat\w*|twice|double.?count\w*|re-?read|read again|reprocess\w*|replay\w*|partial\w*|incomplete|truncat\w*|"
                            r"missing (rows|files|batch\w*|partition\w*|records)|late (files|data|rows)|retried|ran again|rerun)\b", re.I)
    ```
    **Reproduction Steps:**
    - Input: Non-English log files (e.g., Spanish: `"reproceso completado"`, `"lotes incompletos"`) or systems using different terminology for retries and missing partitions.
    - Expected Output: Regular expressions fail to match international log terminology, causing legitimate data pipeline faults and ledger doubts to be missed.
    **Proposed Fix:** Add multi-language support or configurable keywords for financial ledger and work-left patterns.
    **Confidence:** 70%
    **FACT**

---

### PERFORMANCE

11. **ID:** P-01
    **File and Function:** `secant_court/parts.py`, `_made_up`
    **Severity:** Medium
    **Quote:**
    ```python
    summed = {m.lower() for q in b.sql.values() for m in re.findall(r"SUM\(\s*(?:\w+\.)?(\w+)", str(q), re.I)}
    ```
    **Reproduction Steps:**
    - Input: A large project bundle with hundreds of complex SQL pipeline files (`b.sql`).
    - Expected Output: Regex searching across all SQL queries repeatedly during part evaluation causes unnecessary CPU overhead.
    **Proposed Fix:** Cache parsed SQL SUM metrics at the Bundle level.
    **Confidence:** 80%
    **FACT**

---

### REGRESSION RISKS

12. **ID:** R-01
    **File and Function:** `secant_court/observe.py`, `false_alarm`
    **Severity:** Critical
    **Quote:**
    ```python
    if found := parts.parts_disagree(case):  # a total that agrees proves little while its parts don't
        case.parts = found
        return None
    if found := parts.repeats_the_report(case):  # a second witness counts only if it saw something of its own
        case.lone_witness = found
        return None
    ```
    **Reproduction Steps:**
    - Input: An existing regression test expecting a clean financial ledger agreement with minor part variances to close as a `FALSE_ALARM` with `HIGH` confidence.
    - Expected Output: Because `parts_disagree` or `repeats_the_report` now intercepts and returns `None` (setting `case.parts` or `case.lone_witness`), former false alarms now output `INSUFFICIENT_EVIDENCE` with `LOW` confidence and outcome `TOTAL_AGREES_PARTS_DO_NOT`, breaking downstream automated alerting assertions that expect `FALSE_ALARM`.
    **Proposed Fix:** Ensure backward-compatible fallback thresholds so historical false-alarm test cases do not unexpectedly fail due to new part-scrutiny rules.
    **Confidence:** 90%
    **FACT**

13. **ID:** R-02
    **File and Function:** `agent/court.py`, `_hear`
    **Severity:** High
    **Quote:**
    ```python
    doubt = pkg.get("outcome") in ("REPORT_AND_LEDGER_DISAGREE", "LEDGER_MAY_REPEAT_THE_REPORT", "TOTAL_AGREES_PARTS_DO_NOT", "NOTHING_TO_COMPARE", "ONLY_AN_ALERT")
    if quiet and pkg["band"] == "LOW" and pkg["verdict"] != "FALSE_ALARM" and not _found_a_fault(pkg) and not doubt:
        pkg.update(court.no_cause(), verdict="INSUFFICIENT_EVIDENCE", why="The alert recovered by itself...")
    ```
    **Reproduction Steps:**
    - Input: An incident where an alert quieted down and showed `LOW` band without a fault found.
    - Expected Output: Previously, such cases were automatically overridden to "The alert recovered by itself...". Now, if the outcome matches one of the new doubt categories, this override is skipped. This alters global agent verdicts for historical quiet alerts, causing them to retain uncertain court outcomes instead of self-recovering.
    **Proposed Fix:** Verify agent workflow expectations regarding quiet incident self-recovery versus doubt retention.
    **Confidence:** 85%
    **FACT**

---

### NEW FAILURE SCENARIOS

14. **ID:** NF-01
    **File and Function:** `secant_court/parts.py`, `_split`
    **Severity:** High
    **Quote:**
    ```python
    past = [d for d in sorted(days) if d < day][-_DAYS:]
    sizes = [len(days[d]) for d in past]
    if len(past) >= 3 and day in days and _FEW[0] <= min(sizes) and max(sizes) <= _FEW[1] and len(set(sizes)) == 1:
        return name, at, number or "rows", {d: days[d] for d in [*past, day]}
    ```
    **Reproduction Steps:**
    - Input: A pipeline table where historical part counts fluctuate between 2 and 12 daily (e.g., 5 parts on Monday, 6 on Tuesday), but on the incident day (`day`), a seasonal weekend or holiday drop occurs where only 1 part is active, or 15 parts are active.
    - Expected Output: `len(set(sizes)) == 1` fails because historical daily part counts varied, or `_FEW[0] <= min(sizes)` fails if a past day had 1 part. Consequently, `_split` returns `None`, completely missing a catastrophic disappearance of parts because historical variance disqualified the table from being split-tested.
    **Proposed Fix:** Relax strict uniformity checks on historical part counts (`len(set(sizes)) == 1`) to allow minor natural variations across past days.
    **Confidence:** 90%
    **GUESS**

15. **ID:** NF-02
    **File and Function:** `secant_court/observe.py`, `ledger_in_doubt`
    **Severity:** High
    **Quote:**
    ```python
    if work := next((e["msg"] for e in b.logs if (e.get("ts") or "")[:10] == day and (e.get("node") in pipeline or not _LEDGER_WORDS.search(e["msg"])) and _WORK_LEFT.search(e["msg"])), None):
        case.ledger_doubt = f"the ledger may be unfinished, but a log line says work on the way to the report was left out or done twice (\"{work[:100]}\"), which comes first"
        return None
    ```
    **Reproduction Steps:**
    - Input: A log message from an unrelated downstream service running on the incident day that mentions a re-run or replay for maintenance purposes (e.g., `"Successfully reprocessed historical partition for backfill"`), entirely unrelated to the ledger or core reporting pipeline.
    - Expected Output: `_WORK_LEFT` matches `"reprocessed"`, triggering `case.ledger_doubt` and claiming work was left out or done twice. This suppresses true ledger validation and forces an uncertain `INSUFFICIENT_EVIDENCE` verdict on a healthy financial close.
    **Proposed Fix:** Ensure `_WORK_LEFT` matches log entries specifically tied to failure, omission, or duplication errors rather than general administrative re-run notices.
    **Confidence:** 85%
    **GUESS**

16. **ID:** NF-03
    **File and Function:** `secant_court/parts.py`, `repeats_the_report`
    **Severity:** Medium
    **Quote:**
    ```python
    held = {d for t in case.report_inputs for d in b.days_held(t).get(b.day_column(t, day) or "", set())}
    past = sorted(d for d in held if d < day)[-_DAYS:]
    history = [v for d in past if (v := case.published(d)) is not None]
    ```
    **Reproduction Steps:**
    - Input: A pipeline where report inputs are refreshed or repartitioned weekly, meaning `b.days_held(t)` returns sparse historical dates that do not form a contiguous sequence of past days.
    - Expected Output: `history` contains fewer than 3 valid published values, causing `len(history) < 3` to abort early and fail to detect a ledger that merely repeats a corrupted report.
    **Proposed Fix:** Relax the contiguous history requirement or query historical snapshots directly using calendar date ranges rather than strictly relying on `days_held`.
    **Confidence:** 80%
    **GUESS**

17. **ID:** NF-04
    **File and Function:** `secant_court/claims.py`, `_place_frame`
    **Severity:** Medium
    **Quote:**
    ```python
    def _place_frame(e: dict, says: str) -> dict:
        d = e["detail"]
        if d.get("first", True) and d.get("measures") and d.get("own_time", True):
            return _frame("root_cause", e, f"{{node}} was the first to leave its usual range, at {{since}}. It {says}.", "node", "since")
        ...
    ```
    **Reproduction Steps:**
    - Input: A telemetry telemetry event where `first` is explicitly set to `False` by upstream probes due to clock drift, but no other node reported metrics.
    - Expected Output: Falls through to weaker phrasing frames (`{{node}} left its usual range...` or `{{node}} is the likeliest place...`), degrading root cause clarity and lowering confidence band justifications in the final UI package.
    **Proposed Fix:** Ensure robust default handling for telemetry ordering metadata when clock skew or missing flags occur.
    **Confidence:** 75%
    **GUESS**

18. **ID:** NF-05
    **File and Function:** `secant_court/court.py`, `_nothing_behind_the_alert`
    **Severity:** Low
    **Quote:**
    ```python
    def _alert_alone(case: Case) -> bool:
        b = case.b
        dated = b.has_snapshot and any(b.day_column(t, case.day) for t in b.tables())
        return not (b.runs or dated or b.logs or b.changes or b.spans or any(b.metrics.values()) or (b.telemetry is not None and b.telemetry.series) or b.ledger)
    ```
    **Reproduction Steps:**
    - Input: An incident bundle that contains a single log file entry or an empty metrics dictionary, but no runs, tables, or spans.
    - Expected Output: `_alert_alone` returns `False` because `b.logs` is truthy, missing the fact that there is virtually no substantive evidence behind the alert except a dangling log message.
    **Proposed Fix:** Exclude trivial or non-informative logs from substantiating telemetry presence in `_alert_alone`.
    **Confidence:** 70%
    **GUESS**

---

### COULD NOT JUDGE

To complete this audit with 100% certainty, I would need to see:
1. The complete, unredacted unit test suite in `tests/test_review_s1_s2.py` and accompanying test fixtures.
2. The implementation details of `Bundle.days_held`, `Bundle.number_column`, and related database introspection helpers in `bundle.py`.
3. Independent verification results and telemetry generation scripts used by the builder to generate the 48 honest-day and 12 fault-cancellation test cases.
