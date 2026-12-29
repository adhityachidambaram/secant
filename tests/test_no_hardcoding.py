from pathlib import Path


def test_no_hardcoded_bundle_ids_in_core_modules():
    forbidden = ["sample_01_", "sample_02_", "sample_03_", "sample_04_", "sk_live_"]
    for folder in ["agent", "harness", "claims", "dual_llm"]:
        for py_file in Path(folder).glob("*.py"):
            text = py_file.read_text(encoding="utf-8")
            for token in forbidden:
                assert token not in text, f"Found hardcoded '{token}' in {py_file}"
