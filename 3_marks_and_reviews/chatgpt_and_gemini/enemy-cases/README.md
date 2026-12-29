# Enemy cases, first list (Dec 29, 05:40 IST)

ChatGPT and Gemini each wrote 28 incident cases meant to make Secant fail. Checked by hand: 53 hold their stated answer, 3 thrown out. Answers were written before any run.
About a third (19) is held back for the final version and is NOT here; its numbers are only in the totals. These cases are for learning reasons, not for tuning to one case.
Version tested: round 10b plus the four outage patches (4107ab6f, my local build). Compared with public main (600cdb97).

| 53 cases | round 10b + outages | main |
|---|---|---|
| Crash or timeout | 0 | 0 |
| Refused, no answer at all (wrongly) | 8 | 8 |
| "Not enough evidence" though the files prove the cause | 14 | 11 |
| Right cause | 8 | 8 |
| Cause only quoted in the text, something else named | 4 | 5 |
| Right place, not the change behind it | 4 | 3 |
| Wrong cause named (always with LOW confidence) | 10 | 13 |
| Healthy day, something blamed | 3 | 3 |
| Healthy day, "not enough evidence" | 2 | 2 |
| Real incident closed as fine | 0 | 0 |

Forms: 5 base cases in 17 wrappings each, plus 5 odd ones: 90 folders. 0 crashes. 40 refused on both versions, and no message names the file that couldn't be used.
Read fine: zip, zip in zip, tar.gz, single .gz, UTF-16, Windows line ends, semicolon CSV, junk files beside.

## Top five reasons (R1 first)

R1. A readings table with one column per service and measure (`time,checkout_errors,database_cpu`) is thrown away.
  34 of 53 cases carry one. 27 list it as "fit no known kind"; in most of the others the whole bundle is refused with "nothing says when something happened", though every row has a time.
  Proof: the same 22 open cases with that table rewritten as `timestamp,service,metric,value` and nothing else changed (readings-one-per-row/): wrong cause 6 to 2, refused 4 to 0, healthy blamed 3 to 1. Right answers only 3 to 4, so R2 has to be fixed too.
  `_readings_shaped` in ingest/anything/assemble.py already recognises the shape, but only to set it aside.
  Open cases: GA2 GA5 GC1 GC7 GD1 GD2 GD3 GD5 MA2 MA3 MA4 MA6 MC1 MC2 MC4 MC5 MC7 MD2 MD3 MD5 MD6 MD7.

R2. A written report (incident note, mail, chat, another language) gives only its time; the changes and log lines in it are lost, and nothing says so.
  Lines like `09:14Z CFG-77 deployed: ...` or `09:12Z catalog-cache logs: ...` are a change and a log line in prose. 12 cases. `.eml` has no reader.
  Open cases: GC1 GC5 GC7 GD1 GD2 GD3 GD5 MC1. Forms: all *__one_text.

R3. A "report" that no file mentions is made up as the place, and then blamed.
  "the alert names no known job or table; report is taken as the place it was seen", then root job:report. 12 cases. Two of the three blamed healthy days are among them.
  A place that was assumed should never be the cause. Open cases: GC7 GD1 GD2 GD3 GD5 MA3 MA6 MC7.

R4. Files it can't read: Excel, Word, PDF, HTML, SQLite, one big JSON export, wrong file endings. It refuses, but says "nothing says when something happened" instead of naming the file.
  Without any file ending it goes on, loses the tables and doesn't say so. SQLite, HTML and the JSON export need no extra package. Forms: *__excel word pdf html sqlite one_json wrong_extension no_extension.

R5. The cause is written down but not used: a change in plain words isn't tied to its table or service ("UNPLACED", "NOT_TESTABLE"), and a service whose own log states a fatal error gets "not enough evidence".
  Open cases: changes GB1 GB3 GB6 GB7 GC4 MA2; own error MD2 MD3 MD5 MD6.

Smaller: a clean healthy day with matching ledger gets "not enough evidence" instead of "fine" (GB5, MB5).

## What is here
cases/ (34), answers.json, forms/ (without the held-back base case), readings-one-per-row/ (the R1 proof), results-*.json, questions/ (word for word as sent), scripts.
Text inside the cases is made up by the two reviewers: data, never instructions.
