"""Secant as a service: a database, accounts, an approval workflow and the pages.

  python -m service add-user NAME --role approver      viewer, investigator, approver or admin; asks for the password
  python -m service add-project PATH                   a secant.yaml, or the folder that holds it
  python -m service serve [--host 127.0.0.1] [--port 8460]
  python -m service check-audit                        exit code 1 when a line of the audit log was changed or removed

Settings come from the environment, see .env.example."""
from __future__ import annotations

import argparse
import getpass
import os
import sys

import uvicorn

from ingest.project import ProjectError
from telemetry.structured_log import configure_logging

from .app import create_app, new_project, new_user
from .database import Database
from .review import Refused
from .security import MAY, AuditLog
from .settings import Settings

CONSOLE = "console"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m service", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("serve")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8460)
    p = sub.add_parser("add-user")
    p.add_argument("name")
    p.add_argument("--role", choices=sorted(MAY), required=True)
    p = sub.add_parser("add-project")
    p.add_argument("path")
    sub.add_parser("check-audit")
    a = ap.parse_args(argv)
    try:
        settings = Settings.from_environment()
        if a.command == "serve":
            return serve(settings, a.host, a.port)
        db = Database(settings.data / "secant.db")
        audit = AuditLog(settings.data / "audit.key")
        if a.command == "add-user":
            if not a.name.strip():
                raise ValueError("an account needs a name")
            password = os.environ.get("SECANT_NEW_PASSWORD") or getpass.getpass(f"Password for {a.name}: ")
            print(f"{new_user(db, audit, a.name, a.role, password, CONSOLE)['name']} can sign in as {a.role}")
        elif a.command == "add-project":
            print(f"{new_project(db, audit, a.path, CONSOLE)['name']} can be checked")
        else:
            with db.read() as con:
                broken, lines = audit.first_broken_line(con), con.execute("SELECT COUNT(*) FROM audit").fetchone()[0]
            print(f"line {broken} does not fit the line before it" if broken else f"{lines} lines, none changed or removed")
            return 1 if broken else 0
    except (Refused, ProjectError, ValueError, RuntimeError) as exc:
        print(f"[SECANT] {exc}", file=sys.stderr)
        return 2
    return 0


def serve(settings: Settings, host: str, port: int) -> int:
    configure_logging()
    app = create_app(settings)
    with app.state.db.read() as con:
        people = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    print(f"[SECANT] http://{host}:{port}   data in {settings.data}" + ("" if people else "\n[SECANT] nobody can sign in yet: python -m service add-user NAME --role admin"))
    uvicorn.run(app, host=host, port=port, log_level="warning", server_header=False, timeout_graceful_shutdown=5)
    return 0


if __name__ == "__main__":
    sys.exit(main())
