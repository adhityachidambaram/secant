"""A normal install holds requirements.txt and nothing else, so everything the product imports has to be in it."""
import ast
import re
import sys
from importlib.metadata import packages_distributions, requires
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = ("agent", "claims", "dual_llm", "guardrails", "harness", "ingest", "schemas", "secant_court", "service", "telemetry", "tools")


def _name(requirement: str) -> str:
    return re.sub(r"[-_.]+", "-", re.match(r"[A-Za-z0-9_.-]+", requirement).group()).lower()


def test_every_package_the_product_imports_is_in_requirements_txt():
    asked = {_name(line) for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")}
    listed = asked | {_name(line) for package in asked for line in requires(package) or [] if "extra ==" not in line}
    own = {p.name for p in ROOT.iterdir() if p.is_dir()} | {p.stem for p in ROOT.glob("*.py")}
    owners, missing = packages_distributions(), set()
    for folder in PRODUCT:
        for file in (ROOT / folder).rglob("*.py"):
            for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) and node.module and not node.level else []
                for top in {n.split(".")[0] for n in names} - own - set(sys.stdlib_module_names):
                    if not listed & {_name(d) for d in owners.get(top, [top])}:
                        missing.add(f"{file.relative_to(ROOT).as_posix()}: {top}")
    assert not missing
