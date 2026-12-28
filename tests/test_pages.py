"""Every page of the console is drawn with the answers of a running service. It needs the packages of frontend/, and no browser: a page that breaks is found, one that looks wrong is not."""
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from fastapi.testclient import TestClient

from service.app import create_app, new_user
from service.settings import Settings

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
PASSWORD = "a-long-test-password"
pytestmark = [pytest.mark.slow, pytest.mark.skipif(not shutil.which("node") or not (FRONTEND / "node_modules" / "vitest").exists(), reason="the packages of frontend/ are not installed")]


def _ended(client, run: dict) -> dict:
    for _ in range(1200):
        run = client.get(f"/api/runs/{run['id']}").json()
        if run["state"] not in ("queued", "running"):
            return run
        time.sleep(0.05)
    raise AssertionError("the run did not end")


def test_every_page_can_be_drawn_with_real_answers(tmp_path):
    app = create_app(Settings(data=tmp_path / "data", hosts=["127.0.0.1", "localhost"], level=2, signal_seconds=0))
    for name, role in (("ada", "admin"), ("ida", "investigator")):
        new_user(app.state.db, app.state.audit, name, role, PASSWORD, "test")
    with TestClient(app, base_url="http://localhost") as client:
        client.headers["X-CSRF-Token"] = client.post("/api/session", json=dict(name="ada", password=PASSWORD)).json()["csrf"]
        run = _ended(client, client.post("/api/examples/full_03_sql_error").json())
        incident = run["incident_id"]
        client.put(f"/api/incidents/{incident}/owner", json=dict(owner="ida"))
        client.post(f"/api/incidents/{incident}/comments", json=dict(text="Seen on the wall screen as well."))
        servers = [client.post("/api/assets", json=dict(name=name)).json() for name in ("orders-db", "web-1")]
        client.put(f"/api/assets/{servers[1]['asset']['id']}/uses", json=dict(uses=[servers[0]["asset"]["id"]]))
        client.post("/api/collect", headers=dict(Authorization=f"Bearer {servers[0]['key']}"), json=dict(readings=[dict(measure="cpu", at=time.time() - 10 * i, value=12.5) for i in range(60)]))
        cookie = "; ".join(f"{k}={v}" for k, v in client.cookies.items())

        with socket.create_server(("127.0.0.1", 0)) as free:
            port = free.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="critical", lifespan="off"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        while not server.started:
            time.sleep(0.02)
        one = f"/incidents/{incident}"
        pages = [dict(file=f, path=p, at=a, says=s) for f, p, a, s in (
            ("command-center", "/", "/", ["Command Center"]), ("incidents", "/incidents", "/incidents", ["Investigations", "Hand in", "One incident", "INC-", "ida"]), ("war-room", "/incidents/:id", one, ["What happened on the platform", "Seen on the wall screen as well."]),
            ("breakdown", "/incidents/:id/breakdown", f"{one}/breakdown", []), ("causal-graph", "/incidents/:id/graph", f"{one}/graph", ["Causal graph", "Step through time", "The whole picture"]),
            ("evidence", "/incidents/:id/evidence", f"{one}/evidence", ["Evidence"]), ("replay-lab", "/incidents/:id/replay", f"{one}/replay", ["Replay"]), ("live-run", "/runs/:id", f"/runs/{run['id']}", []),
            ("run-breakdown", "/runs/:id/breakdown", f"/runs/{run['id']}/breakdown", []), ("intake", "/intake", "/intake", []), ("map", "/map", "/map", ["Monitoring", "Server map", "orders-db", "web-1"]),
            ("connections", "/connections", "/connections", ["Data projects", "orders-db", "Connect a project"]), ("signals", "/signals", f"/signals?server={servers[0]['asset']['id']}", ["Live signals", "orders-db"]), ("remediation", "/remediation", "/remediation", []), ("approvals", "/approvals", "/approvals", ["Fix and Approve", "Repair plans"]),
            ("benchmarks", "/benchmarks", "/benchmarks", ["Proof and Admin", "Audit log", "Benchmarks"]), ("playbooks", "/playbooks", "/playbooks", []), ("people", "/people", "/people", ["ada", "ida"]),
            ("audit", "/audit", "/audit?who=ada&words=shop", ["Audit log", "No line fits"]), ("audit", "/audit", "/audit?who=ada", ["owner set".capitalize(), "found."]), ("account", "/account", "/account", ["ada"]))]
        listed = set(re.findall(r'import\("@/pages/([\w-]+)"\)', (FRONTEND / "src" / "app" / "routes.tsx").read_text(encoding="utf-8")))
        assert listed == {p["file"] for p in pages}, "a new page needs its address here"
        try:
            done = subprocess.run([shutil.which("node"), "node_modules/vitest/vitest.mjs", "run", "src/pages/pages.test.ts"], cwd=FRONTEND, capture_output=True, text=True, encoding="utf-8", timeout=300,
                                  env=os.environ | dict(PAGES_OF_SERVICE=json.dumps(dict(url=f"http://127.0.0.1:{port}", cookie=cookie, pages=pages)), NO_COLOR="1"))
        finally:
            server.should_exit = True
            thread.join(10)
    assert done.returncode == 0, done.stdout[-6000:] + done.stderr[-2000:]
