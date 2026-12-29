# Round 10c follow-up

This tree starts from `1_code_to_use/secant/` at commit `1f42de599c97e71e68bb1d8e845c6995cd9ad13d`. The repository root is now the application root. The historical archive is retained in the original commit. Run from the directory containing this project's main README.

## What changed

- Missing or invalid alert kind is flagged. When observed and expected numbers differ, the investigation can still compare them. A missing observation alone does not imply a freshness failure.
- A volume increase no longer clears a suspicious input solely because a different input grew normally. A sudden high share of repeated, formerly unique identifier values also blocks that explanation. This check does not prove a duplicate load.
- A wide timestamped CSV can supply service readings. A job failure found in logs is retained alongside those readings. Ambiguous tables continue through the original reader.
- Plain email bodies, text PDFs, DOCX paragraphs and visible XLSX sheets with cached values are accepted as partial evidence. Review the manifest. Images, encrypted documents, attachments and uncached formulas need separate evidence. No macros or formulas run.
- Sensitive fields cover nested values, authorization and cookie headers, and additional session fields. Supply sanitized incident exports. These tests do not establish full coverage of sensitive data.
- Low-confidence changes with outstanding checks now list those checks as missing evidence. A human reviewer can compare two isolated outputs with identical input. Secant does not deploy changes or automatically execute a fix.

## Reproduce

Use Python 3.13 and a fresh virtual environment. Choose unused output directories for each run.

```sh
python -m pip install -r requirements-dev.txt
python scripts/check_setup.py
python -m pytest -q
python -m bench.level2 --seed 8472901 --out runs/followup
python -m bench.level2_verify --root runs/followup --paired runs/followup-pairs
```

## Results and unresolved cases

The [20 generated cases](results.json) had unchanged input digests and pending human approval. All 18 injected causes ranked first, including two provisional code changes. Sixteen had the expected first action and target. Both controls passed. Five of nine replay checks passed. Four estimated outcomes blocked approval. Seven other plans lacked measured replay. A correct first action does not prove that a proposed repair works.

Independent exports confirmed the [SQL correction](bad_edit+legit_edit.json) and [timeout recovery](timeout+legit_edit.json). The [unit correction](wrong_unit+legit_edit.json) remained inconclusive. The total recovered, but intermediate measurements need more history or a trusted export. The verifier reports this as unresolved.

The archived external review contains 34 available cases and omits 19 held-out cases. On the 34, the archived grader counted six correct both before and after the change. Wrong causes fell from six to three, healthy cases blamed fell from three to one, and incorrect refusals fell from five to two. The agent abstained more often. This comparison measures the available development cases only. It does not establish higher accuracy on unseen incidents.

Remaining priorities include extracting changes from prose, validating multi-fault explanations against independent evidence, checking repeated loads without stable identifiers, and obtaining a controlled application release comparison. Do not use unconfirmed recommendations as proof of recovery.
