# What I'm least sure of (builder, round 9)
- The A1 guard compares the alert's number with the number read for the report (0.2% apart is enough). An alert that rounds its number more coarsely than that would no longer be closed as fine on an honest day. The guard set's healthy groups didn't change, but none of them rounds the alert's number.
- The new secret patterns: a phone number without its country code is only masked after a word like "call", "phone" or "mobile", and "Basic" is only masked when 16 or more characters follow it, including a digit. Secrets written in other ways still get through.
- 0029 (GitHub's check, seed 62): two explanations each close the gap to the ledger, and the court settles on the wrong one at MEDIUM. Main does the same. Not fixed.
- The guard set ran on 1378bd3. Its engine files are the same as 11ffdfb3 except for one unused import in where.py. The whole suite, ruff, the setup check and the 66-incident check ran on 11ffdfb3 itself.
