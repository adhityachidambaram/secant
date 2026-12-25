"""The service with the demonstration's routes and one account for every role, for the walk through the console: walk.ts starts it.

  python -m frontend.e2e.serve <data folder> <port> <folder of the built console>"""
import os
import sys
from pathlib import Path

import uvicorn

import service.app as service
from demo.web import create
from service.security import MAY

if __name__ == "__main__":
    home, port, web = Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    service.WEB = web
    app = create(home)
    for role in MAY:
        service.new_user(app.state.db, app.state.audit, f"walk {role}", role, os.environ["WALK_PASSWORD"], "walk")
    print("ready", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning", server_header=False, timeout_graceful_shutdown=2)
