# Third-Party Attributions

Secant is original work by Team Goofygenhacks, informed by the following prior research and open-source concepts:

- **Flow-of-Action** — Structured action-flow reasoning for incident investigation.
- **OpenRCA** — Open-source root cause analysis benchmarking and evaluation methodology.
- **Cloud-OpsBench** — Cloud operations incident benchmarking patterns.
- **Proof-Carrying Claims** — Verifiable claim frames grounded in immutable evidence stores.
- **CaMeL** — Capability-based privilege separation between planner and extractor LLMs.
- **MCPTox** — Tool-manifest poisoning defenses and SHA-256 descriptor pinning.
- **OpsHarness** — Deterministic execution harnesses for operational agents.
- **LLM-Redactor** — Correlation-preserving semantic redaction of secrets and PII.

## Software used by the merged build

| Package | Licence | Use |
|---|---|---|
| DuckDB | MIT | Read-only replay of SQL on the bundle snapshot (Court, P2) |
| Pydantic | MIT | Schemas |
| PyYAML | MIT | Playbooks and contracts |
| Jinja2 | BSD-3-Clause | HTML approval package |
| httpx | BSD-3-Clause | Optional model calls only (imported lazily) |
| pytest | MIT | Tests |

Ideas behind the Court are credited in `docs/court_design.md` and `MERGE_MANIFEST.md`: delta debugging (Zeller 1999),
counterfactual causation (Halpern and Pearl 2005), Deequ (2018), CaMeL (2025), Proof-Carrying Numbers (2025).
AI coding help: the Court and the merge were written with an AI coding assistant; declare it with the team's own tools.
