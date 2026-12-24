"""Everything at once: a small company, Secant watching it, and you causing the trouble.

  python -m demo.live [--port 8460]

Makes the company (Git repository, warehouse, nightly pipeline, finance ledger) in a new folder under outputs/, starts the service on it and
prints who can sign in. Then type: cases, break CASE, night, fix, quit. Secant is never told anything; it finds the new day by itself."""
from __future__ import annotations

import argparse
import logging
import secrets
import sys
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

import uvicorn

from demo.shop import CASES, Shop
from service.app import create_app, new_project, new_user
from service.database import Database
from service.settings import Settings

PEOPLE = ("investigator", "approver", "admin")
HELP = "commands: cases | break CASE | night | fix | quit"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m demo.live", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8460)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args(argv)
    folder = Path("outputs") / f"live-{datetime.now():%Y%m%d-%H%M%S}"
    shop = Shop(folder / "shop")
    print("Making the company and running its first quiet nights ...")
    shop.create(a.seed)
    server, password, db = _serve(folder, shop, a.host, a.port)
    print(f"\n  open      http://localhost:{a.port}\n  sign in   {', '.join(PEOPLE)}\n  password  {password}   (made for this run only)\n  company   {shop.folder}\n\n{HELP}")
    try:
        for line in sys.stdin:
            word, _, rest = line.strip().partition(" ")
            if word == "quit":
                break
            if word in ("night", "fix"):
                _until_checked(db, shop)
            print(_obey(shop, word, rest.strip()), flush=True)
    except KeyboardInterrupt:
        pass
    server.should_exit = True
    return 0


def _serve(folder: Path, shop: Shop, host: str, port: int) -> tuple[uvicorn.Server, str, Database]:
    settings, password = Settings(data=folder / "service", watch_seconds=2, level=2), secrets.token_urlsafe(9)
    app = create_app(settings)
    for role in PEOPLE:
        new_user(app.state.db, app.state.audit, role, role, password, "demo")
    new_project(app.state.db, app.state.audit, str(shop.folder), "demo")
    server = uvicorn.Server(uvicorn.Config(app, host=host, port=port, log_level="warning", server_header=False, timeout_graceful_shutdown=3))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        if not thread.is_alive():
            raise SystemExit(f"the service could not start; is port {port} taken?")
        time.sleep(0.05)
    return server, password, app.state.db


def _until_checked(db: Database, shop: Shop, patience: float = 60) -> None:
    """DuckDB can't open a file for reading while the pipeline writes to it, so a night starts after Secant has looked at the day before."""
    day, end, told = str(shop.today - timedelta(days=1)), time.monotonic() + patience, False
    while time.monotonic() < end:
        with db.read() as con:
            looked, busy = con.execute("SELECT COALESCE(SUM(day = ? AND state IN ('quiet', 'incident')), 0), COALESCE(SUM(state IN ('queued', 'running')), 0) FROM runs", [day]).fetchone()
        if looked and not busy:
            return
        if not told:
            print(f"one moment: Secant is still looking at {day}", flush=True)
            told = True
        time.sleep(0.2)


def _obey(shop: Shop, word: str, rest: str) -> str:
    try:
        if word == "cases":
            return "\n".join(f"  {name:18} {what}" for name, what in CASES.items())
        if word == "break":
            return f"{shop.today}: {shop.spoil(rest)}. Now run: night" if rest in CASES else "break what? " + ", ".join(CASES)
        if word == "night":
            return f"the nightly run for {shop.night()} is done; Secant looks at new days every 2 seconds"
        if word == "fix":
            return f"the engineer reverted the commit and ran {shop.fix()} again; press 'Check the fix' on the incident"
    except Exception as exc:  # a slip on stage must not end the show
        logging.getLogger("secant.demo").exception("command failed")
        return f"that did not work: {exc}"
    return HELP


if __name__ == "__main__":
    sys.exit(main())
