"""The platform under observation in the demo. Not part of Secant: Secant only reads it."""
from importlib.util import find_spec

if missing := [name for name in ("duckdb", "fastapi", "pydantic", "uvicorn", "yaml") if find_spec(name) is None]:
    raise SystemExit(f"This Python doesn't have {', '.join(missing)}. Run setup.ps1 or setup.sh once, then use the Python in .venv (docs/setup.md).")
