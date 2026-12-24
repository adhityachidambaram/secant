"""Build the nine full-evidence bundles, one per failure class, each rebuilt from a public outage.

python -m scripts.build_full_bundles

The answer keys go to tests/full_bundle_keys.json, never into a bundle: the agent cannot see them.
"""
from __future__ import annotations

import json
from pathlib import Path

from bench.scenarios import forge, outages

ROOT = Path(__file__).resolve().parent.parent
BUNDLES = {
    "full_01_pipeline_failure": (outages, "travis_images", 1),
    "full_02_schema_change": (forge, "real_circleci", 2),
    "full_03_sql_error": (outages, "uber_commission", 1),
    "full_04_cloud_service": (forge, "real_gcp", 1),
    "full_05_access": (outages, "pubsub_metadata", 1),
    "full_06_config_change": (outages, "github_zookeeper", 2),
    "full_07_dependency": (forge, "real_aws", 3),
    "full_08_data_quality": (outages, "samsung_unit", 1),
    "full_09_code_defect": (outages, "equifax_static_date", 1),
}


def main() -> dict:
    keys = {}
    for name, (maker, case, seed) in BUNDLES.items():
        folder = ROOT / "bundles" / name
        key = maker.build(folder, seed, case)
        (folder.parent / f"{name}.key.json").unlink()
        keys[name] = dict(source=(maker.SOURCES if maker is outages else maker.REAL_SOURCES)[case],
                          accept=key.get("accept") or [c for c in (key["cause"], key.get("also")) if c])
    (ROOT / "tests" / "full_bundle_keys.json").write_text(json.dumps(keys, indent=1), encoding="utf-8", newline="\n")
    return keys


if __name__ == "__main__":
    print(f"built {len(main())} bundles")
