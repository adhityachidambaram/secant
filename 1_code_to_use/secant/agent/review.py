"""Review one approval package in a browser on this machine and record approve, reject or send back.

python -m agent.review --package outputs/<id>/approval_package.json

It listens on 127.0.0.1 only and writes only the decision files next to the package. It never applies a fix.
"""
from __future__ import annotations

import argparse
import hmac
import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from pydantic import ValidationError

from agent.decide import past_decisions, read_evidence, save_decision
from agent.gate import StalePlan
from report.html_renderer import render_approval_html
from schemas.approval_package import ApprovalPackage

MAX_BODY = 16_384
FIELDS = ("decision", "reviewer", "reason", "plan_hash")


def _page(path: Path, token: str) -> str:
    return render_approval_html(ApprovalPackage.model_validate_json(path.read_text(encoding="utf-8")), read_evidence(path), token, past_decisions(path))


def make_server(path: Path, port: int = 0) -> ThreadingHTTPServer:
    token = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status: int, body: str, kind: str = "application/json") -> None:
            data = body.encode("utf-8")
            self.send_response(status)
            for name, value in (("Content-Type", f"{kind}; charset=utf-8"), ("Content-Length", str(len(data))), ("Cache-Control", "no-store"),
                                ("X-Frame-Options", "DENY"), ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer")):
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(data)

        def _fail(self, status: int, error: str) -> None:
            self.close_connection = True
            self._send(status, json.dumps({"error": error}))

        def _local(self) -> bool:
            """Another site can point its own name at this address, so the name it used must be ours."""
            return self.headers.get("Host") in {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}

        def do_GET(self) -> None:
            if not self._local():
                return self._fail(403, "this page opens only from this machine")
            if self.path != "/":
                return self._fail(404, "not found")
            try:
                self._send(200, _page(path, token), "text/html")
            except (OSError, ValueError):
                self._fail(500, "the package could not be read")

        def do_POST(self) -> None:
            if not self._local() or not hmac.compare_digest(self.headers.get("X-Secant-Token", "").encode(), token.encode()):
                return self._fail(403, "reload the page and try again")
            if self.path != "/decision":
                return self._fail(404, "not found")
            try:
                size = int(self.headers.get("Content-Length", ""))
            except ValueError:
                size = -1
            if not 0 < size <= MAX_BODY:
                return self._fail(413, "the decision is empty or too long")
            try:
                body = json.loads(self.rfile.read(size))
                if not isinstance(body, dict) or not all(isinstance(body.get(f), str) for f in FIELDS):
                    return self._fail(400, "the decision is incomplete")
                record = save_decision(path, *(body[f] for f in FIELDS))
            except StalePlan as exc:
                return self._fail(409, str(exc))
            except ValidationError:
                return self._fail(409, "the package is no longer valid")
            except ValueError as exc:
                return self._fail(400, str(exc))
            except OSError:
                return self._fail(500, "the decision file could not be written")
            self._send(200, json.dumps(record))

        def log_message(self, *args) -> None:
            return

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Review an approval package in the browser")
    ap.add_argument("--package", required=True)
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args(argv)
    path = Path(a.package)
    if not path.is_file():
        ap.error(f"no package at {path}")
    try:
        _page(path, "")
    except (OSError, ValueError):
        ap.error(f"{path} is not a package that Secant wrote")
    server = make_server(path, a.port)
    print(f"Review {path} at http://127.0.0.1:{server.server_port}/  (Ctrl+C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
