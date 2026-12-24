"""Run the Court on one evidence folder and print its package: python -m secant_court <folder> [--full]

The approval package, its page and the human gate live in agent/ and service/; this is the engine on its own."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import court

_SHORT = ("verdict", "root", "root_summary", "band", "confidence", "confidence_caps", "domain", "missing_evidence", "seconds")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="secant_court")
    ap.add_argument("folder", type=Path)
    ap.add_argument("--full", action="store_true", help="print every suspect, test, piece of evidence and trace step")
    a = ap.parse_args(argv)
    pkg = court.investigate(a.folder)
    print(json.dumps(pkg if a.full else {k: pkg[k] for k in _SHORT}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
