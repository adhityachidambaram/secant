# Secant — Agent & Contributor Guidelines

## Identity
- **Project:** Secant (Read-Only, Falsification-First RCA Agent)
- **Team:** Goofygenhacks (IITM FedEx SMART Center Hackathon, Shaastra 2027)
- **Mode:** Strictly read-only advisor. Never an operator.

## Non-Negotiable Rules
1. **Read-Only Only:** Only `get`, `list`, `fetch`, `read`, `search` verbs are permitted in `tools/`. Any write/mutate/restart/redeploy/permission-edit call must be blocked and logged.
2. **Mandatory Human Approval Gate:** Every run must terminate at `gate_status = "pending_human_approval"`.
3. **Zero Hard-Coding:** No incident IDs, table names, or canned error strings in `agent/`, `harness/`, `claims/`, or `dual_llm/`.
4. **Evidence Grounding:** Every RCA claim must reference immutable `evidence_id`s from `evidence_store.json`. Missing/invalid IDs fail closed as `UNVERIFIED`.
5. **Untrusted Data Handling:** Logs, commits, tickets, and source rows are `taint: untrusted_external`. `P-LLM` never sees raw untrusted text; `Q-LLM` has zero tool permissions.
6. **Sensitive Data Protection:** Secrets, tokens, credentials, and PII must be redacted into stable per-incident placeholders (`<REDACTED_KEY_1>`, etc.) before any LLM call or report export.
7. **Level 1 Scope:** Keep `remediation_recommendation` as `null` in Level 1.
8. **Code Style:** Python 3.13, Pydantic v2, clean and concise without unnecessary inline comments. No fake stubs or TODO logic.
