# Secant incident research

What goes wrong in real data platforms and cloud services, why, and how well Secant finds it. The folder holds a checked collection of published incidents, a small system in which the same mechanisms really happen, and the scores of Secant on both that system and outside research data.

## What is in it

| Part | File | Content |
|---|---|---|
| Published incidents | [master_incident_catalog.csv](master_incident_catalog.csv), [normalised_incidents.jsonl](normalised_incidents.jsonl) | 303 incidents, 2011 to 2026, each read from the page or status entry of the organisation itself (one from a secondary source) |
| Failure classes | [incident_taxonomy.json](incident_taxonomy.json) | nine classes, plus physical events, with the subtypes found |
| Where it comes from | [source_references.json](source_references.json), [download_manifest.csv](download_manifest.csv) | address, date and checksum of every source, and every refusal |
| Repositories | [github_repository_catalog.csv](github_repository_catalog.csv) | 60 chosen, 58 opened and inspected |
| Papers | [research_paper_catalog.csv](research_paper_catalog.csv) | 62 papers, read at abstract level |
| Datasets | [dataset_inventory.csv](dataset_inventory.csv), [dataset_provenance.json](dataset_provenance.json) | what was taken, what was not and why |
| Rebuilt failures | [reconstruction_manifest.jsonl](reconstruction_manifest.jsonl) | real mechanisms run on a small test system and measured, and outages retold on a data platform |
| Drawn systems | `reconstructed_incidents/systems/` | 686 small systems, each drawn at random with its own names and connections, run and broken on purpose: 396 to learn from, 152 of the first test, 138 of the second |
| Variations | [synthetic_scenario_manifest.jsonl](synthetic_scenario_manifest.jsonl) | changed copies with seeds: noise, gaps, weaker faults, misleading signs, two faults at once |
| Tests and scores | [model_evaluation_plan.md](model_evaluation_plan.md), [reports/](reports/) | the plan, written before the scores, and the results: [findings.md](reports/findings.md) |
| Checks | [validation_report.json](validation_report.json) | what was checked, and what was set aside |

[architecture.md](architecture.md) shows how the parts fit together, [reproducibility.md](reproducibility.md) how to run everything again.

## Evidence levels

| Level | Meaning | Here |
|---|---|---|
| 1 | Official postmortem that states the cause | 174 |
| 2 | Official report with part of the details | 128 |
| 3 | Credible secondary source | 1 |
| 4 | Research data with known faults | see the dataset inventory |
| 5 | Rebuilt here, readings measured | see the reconstruction list |
| 6 | Changed copy or made-up scenario | see the synthetic list |

Levels are never added together. Rebuilt readings are never called data of the original incident.

## How the incidents were read

The causes were read and summed up by an AI model, Claude, from the text of each page, in its own words. Dates were compared with the page. A second look at 15 records picked at random found no cause that disagreed with its page. Nobody else has checked them yet. Where a page did not state a cause, the incident was set aside, not guessed: 1,945 further status entries are listed in `metadata/discovered_not_verified.csv` and counted nowhere.

No organisation published raw readings with its incident, so every record says that they are missing.

## Licences

Text, code and data of others are not in this repository; only addresses, checksums and our own notes are. The licence of each dataset and repository is in its catalogue.
