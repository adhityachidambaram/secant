# Faults proven after the register was last written

Same version and same severity words as `register/auditor.md`. "Still running" means stopped by the probe after 100 seconds, not proven endless.

| # | Severity | Place | What happens | Reproduce | Owner |
|---|---|---|---|---|---|
| S1 | **high** | ingest/anything, reading of .gz files | A single .log.gz that unpacks to 4 GB was still running after 100 s. The same size as .tar.gz (6.3 s) or 5 GB as .zip (4.0 s) is refused with "too large once unpacked". | sec1.py gz_bomb_4GB | Gap fixer (ingest) |
| S2 | **high** | ingest/anything, YAML | Two YAML files of under 1 KB, whose entries point at each other 9 times over 8 levels, were still running after 100 s. The same trick with plain lists did no harm. | sec1.py yaml_bomb_maps, yaml_bomb_records | Gap fixer (ingest) |
| S3 | **high** | ingest/anything, limits on size | Limits count unpacked bytes, not the work or memory they cause. A zip with 190 MB of JSON was still running after 100 s. 12 inner zips of 150 MB: 74 s and 1,795 MB of memory. 49 MB of JSON: 32 s and 843 MB. An Avro file with 20 records of 50 MB: 5.9 s and 1,134 MB. | sec1.py zip_with_190MB_json, zip_of_12_zips_of_150MB, json_49MB, avro_bomb | Gap fixer (ingest) |
| S4 | **high** | ingest/anything, limit on the number of files | Of 3,006 files, 1,006 are left out by name order. The job runs and the query of the incident were among them, so the answer became "not enough evidence". It does say that files were left out, but not which kinds. Idea: read the known kinds first. | sec1.py three_thousand_files | Gap fixer (ingest) |
| S5 | **high** | config/redaction_patterns.yaml | Secrets that reach the approval package and the evidence store unmasked: tokens of GitLab, Hugging Face, SendGrid and Google sign-in, a Slack webhook, an Azure account key, a webhook signing secret, a Basic sign-in header, "the password is X", a quoted "pwd" field, a 10-digit phone number without +91, an IPv6 address. Masked everywhere: password=, AWS key, email, card, Aadhaar, +91 phone, password inside a database address. | sec2.py secrets | Builder |
| S6 | medium | approval package | A secret inside a file's NAME reaches the package. Secrets in table rows, in an SQL comment and in a .env file didn't. | sec2.py places | Builder |
| S7 | **high** | ingest/anything/measurements.py | Two ledgers that disagree: the file read last wins, with no word about it. The reference became the wrong report's own number (4,602.72). | sec3.py | Gap fixer (ingest) |
| B10 | medium | secant_court, choice of cause | The report equals the ledger, but the alert is of the kind "value_mismatch". Two edits that cancel out (times 2, times 0.5) beside 5 honest ones: the job is named as likely cause at MEDIUM in 7 of 8. With the alert kind "unusual_level" and honest edits it's correctly closed as a false alarm. | inter.py, kind.py | Builder |

S7 and S5 come from output that I read at the time but didn't save. Run the scripts again to see it. `results/sec1.txt` holds the full output for S1 to S4.
