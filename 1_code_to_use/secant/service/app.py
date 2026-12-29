"""The HTTP side: who may ask for what, and the pages. Every rule about people and permissions is enforced here, on the server."""
import asyncio
import hmac
import json
import logging
import mimetypes
import re
import secrets
import sqlite3
import time
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, Header, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from ingest.project import ProjectError, load_project
from report.html_renderer import render_approval_html
from schemas.evidence import EvidenceRecord
from schemas.reasoning_trace import ReasoningTrace

from . import assets, breakdown, desk, handed_in, knowledge, measured, review, shapes
from .database import Database, now
from .intake import LARGEST_FILE, MOST_BYTES, Intakes
from .readings import Readings
from .runs import Runner
from .security import MAY, AuditLog, Denied, Person, digest, find_lines, hash_password, password_fits, person_of, sign_in, too_many_failures
from .settings import Settings
from .watching import Watch
from .without import Without

log = logging.getLogger("secant.service")
WEB = Path(__file__).resolve().parent.parent / "web"
MEASURED = Path(__file__).resolve().parent.parent / "docs" / "results" / "summary.json"
for _suffix, _kind in ((".js", "text/javascript"), (".css", "text/css"), (".svg", "image/svg+xml"), (".woff2", "font/woff2")):
    mimetypes.add_type(_kind, _suffix)  # Windows takes these from the registry, where any program can change them, and a browser refuses a script of another type
LARGEST_BODY = 64 * 1024
LARGEST_UPLOAD = 14 * 1024 * 1024  # only for handing in files: their 10 MB in base64, and the names
_ONE_FILE = re.compile(r"/api/intake/[0-9a-f]+/files")  # one file as it is, written to disk while it arrives
_SAFE = ("GET", "HEAD", "OPTIONS")
_WORDS = {"read": "read this", "check": "start a check", "decide": "decide on a plan", "manage": "manage people and projects"}
_HEADERS = {
    "content-security-policy": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; form-action 'self'; "
                               "base-uri 'none'; frame-ancestors 'none'",
    "x-content-type-options": "nosniff", "x-frame-options": "DENY", "referrer-policy": "no-referrer", "cross-origin-opener-policy": "same-origin",
    "cross-origin-resource-policy": "same-origin", "permissions-policy": "camera=(), geolocation=(), microphone=()"}
_RUN = "SELECT r.*, p.name AS project FROM runs r JOIN projects p ON p.id = r.project_id"
_INCIDENT = (f"SELECT i.*, p.name AS project, {desk.NUMBER} AS number, ({desk.OWNER}) AS owner, (SELECT COUNT(*) FROM comments c WHERE c.incident_id = i.id) AS comments "
             "FROM incidents i JOIN projects p ON p.id = i.project_id JOIN incident_numbers n ON n.incident_id = i.id")


def _problem(status: int, why: str, reference: str) -> JSONResponse:
    return JSONResponse(dict(error=why, reference=reference), status)


class Guard:
    """Around every request: a number to find it in the log, a limit on its size, a check that a change comes from our own pages, safe headers,
    and an answer without internals when something breaks."""

    def __init__(self, app, https: bool) -> None:
        self.app = app
        extra = {"strict-transport-security": "max-age=31536000"} if https else {}
        self.headers = [(k.encode(), v.encode()) for k, v in (_HEADERS | extra).items()]

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        reference, started, sent = secrets.token_hex(6), time.perf_counter(), []
        scope.setdefault("state", {})["reference"] = reference

        async def dressed(message) -> None:
            if message["type"] == "http.response.start":
                sent.append(message["status"])
                has = {k.lower() for k, _ in message["headers"]}
                private = [(b"cache-control", b"no-store")] if scope["path"].startswith("/api") else [(b"cache-control", b"no-cache")]
                message = {**message, "headers": [*message["headers"], *(h for h in [*self.headers, *private] if h[0] not in has), (b"x-reference", reference.encode())]}
            await send(message)
        try:
            if refusal := self._refuse(scope, reference):
                await refusal(scope, receive, dressed)
            else:
                await self.app(scope, receive, dressed)
        except Exception:
            log.exception("request failed", extra=dict(reference=reference))
            if not sent:
                await _problem(500, "something broke on our side; nothing was changed", reference)(scope, receive, dressed)
        log.info("request", extra=dict(reference=reference, method=scope["method"], path=scope["path"], status=sent[0] if sent else 500, ms=round(1000 * (time.perf_counter() - started))))

    @staticmethod
    def _refuse(scope, reference: str) -> JSONResponse | None:
        if scope["method"] in _SAFE:
            return None
        headers = {k.decode("latin-1"): v.decode("latin-1") for k, v in scope["headers"]}
        length = headers.get("content-length", "0")
        limit = LARGEST_UPLOAD if scope["path"] == "/api/uploads" else LARGEST_FILE if scope["method"] == "PUT" and _ONE_FILE.fullmatch(scope["path"]) else LARGEST_BODY
        if "transfer-encoding" in headers or not length.isdigit() or int(length) > limit:
            return _problem(413, "the request is too large, or does not say how large it is", reference)
        if (origin := headers.get("origin")) and urlsplit(origin).netloc != headers.get("host"):
            return _problem(403, "this request came from another site", reference)
        return None


def create_app(settings: Settings | None = None, extra: Callable[[FastAPI], None] | None = None) -> FastAPI:
    """`extra` adds routes of whoever runs the service, such as the demonstration's; the service itself adds none."""
    settings = settings or Settings.from_environment()
    db, cookie = Database(settings.data / "secant.db"), "__Host-secant" if settings.https else "secant"
    audit = AuditLog(settings.data / "audit.key")
    runner = Runner(db, settings, audit)
    intakes, readings, less = Intakes(settings.data), Readings(settings.data / "readings.db"), Without(db, settings.data, settings.level, runner.aside)
    watch = Watch(db, readings, runner, audit, settings.data)

    @asynccontextmanager
    async def life(_: FastAPI) -> AsyncIterator[None]:
        lock = _only_one(settings.data / "service.lock")
        with db.write() as con:
            knowledge.load_playbooks(con)
        runner.start()
        watch.start(settings.signal_seconds)
        yield
        await run_in_threadpool(watch.stop)
        await run_in_threadpool(runner.stop)
        lock.close()

    app = FastAPI(title="Secant", version="1.0.0", description="Finds out why a number is wrong, and waits for a person. Secant reads; it never changes the platform it looks at.",
                  docs_url=None, redoc_url=None, openapi_url="/api/openapi.json", lifespan=life,
                  responses={code: dict(model=shapes.Problem) for code in (401, 403, 404, 409, 422)})
    app.state.runner, app.state.db, app.state.audit = runner, db, audit
    app.state.watch, app.state.readings = watch, readings
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.hosts)
    app.add_middleware(Guard, https=settings.https)
    _name_problems(app)

    # who is asking --------------------------------------------------------------------------------------------------------------------
    def signed_in(request: Request) -> Person:
        with db.read() as con:
            who = person_of(con, request.cookies.get(cookie))
        if who is None:
            raise Denied(401, "sign in first")
        if request.method not in _SAFE and not hmac.compare_digest(request.headers.get("x-csrf-token", "").encode(), who.csrf.encode()):
            raise Denied(403, "the page is out of date; reload it and try again")
        return who

    def allowed(what: str):
        def check(who: Annotated[Person, Depends(signed_in)]) -> Person:
            if not who.may(what):
                raise Denied(403, f"your role ({who.role}) may not {_WORDS[what]}")
            return who
        return Depends(check)
    Anyone, Reader, Checker = Annotated[Person, Depends(signed_in)], Annotated[Person, allowed("read")], Annotated[Person, allowed("check")]
    Decider, Manager = Annotated[Person, allowed("decide")], Annotated[Person, allowed("manage")]

    def me(who: Person) -> dict:
        return dict(name=who.name, role=who.role, may=sorted(MAY[who.role]), csrf=who.csrf)

    # sessions -------------------------------------------------------------------------------------------------------------------------
    @app.post("/api/session", response_model=shapes.Me, tags=["session"], summary="Sign in")
    def open_session(body: shapes.SignIn, request: Request, response: Response) -> dict:
        address = request.client.host if request.client else "unknown"
        with db.read() as con:
            if too_many_failures(con, body.name, address, settings.login_attempts, settings.login_window_minutes):
                raise Denied(429, "too many failed tries; wait a few minutes")
        try:
            with db.write() as con:
                who, token = sign_in(con, body.name, body.password, address, settings.session_hours)
                audit.add(con, who.name, "signed in", who.name)
        except Denied:
            with db.write() as con:
                con.execute("INSERT INTO login_failures VALUES (?, ?, ?)", [body.name, address, now()])
                audit.add(con, "unknown", "sign-in failed", "session", address=address)
            raise
        response.set_cookie(cookie, token, max_age=int(settings.session_hours * 3600), httponly=True, samesite="strict", secure=settings.https, path="/")
        return me(who)

    @app.get("/api/session", response_model=shapes.Me, tags=["session"], summary="Who am I")
    def read_session(who: Anyone) -> dict:
        return me(who)

    @app.delete("/api/session", status_code=204, tags=["session"], summary="Sign out")
    def close_session(request: Request, response: Response, who: Anyone) -> None:
        with db.write() as con:
            con.execute("DELETE FROM sessions WHERE token_hash = ?", [digest(request.cookies.get(cookie, ""))])
            audit.add(con, who.name, "signed out", who.name)
        response.delete_cookie(cookie, path="/", secure=settings.https, httponly=True, samesite="strict")

    @app.post("/api/session/password", status_code=204, tags=["session"], summary="Change my password; every other session of mine ends")
    def change_password(body: shapes.NewPassword, request: Request, who: Anyone) -> None:
        with db.write() as con:
            if not password_fits(body.old, con.execute("SELECT password FROM users WHERE id = ?", [who.id]).fetchone()["password"]):
                raise Denied(403, "the old password is wrong")
            con.execute("UPDATE users SET password = ? WHERE id = ?", [hash_password(body.new), who.id])
            con.execute("DELETE FROM sessions WHERE user_id = ? AND token_hash <> ?", [who.id, digest(request.cookies.get(cookie, ""))])
            audit.add(con, who.name, "password changed", who.name)

    # people and projects --------------------------------------------------------------------------------------------------------------
    @app.get("/api/users", response_model=list[shapes.User], tags=["people"], summary="Everybody with an account")
    def list_users(_: Manager) -> list[dict]:
        with db.read() as con:
            return [dict(r) for r in con.execute("SELECT id, name, role, active, created_at FROM users ORDER BY name")]

    @app.post("/api/users", response_model=shapes.User, status_code=201, tags=["people"], summary="Give somebody an account")
    def add_user(body: shapes.NewUser, who: Manager) -> dict:
        return new_user(db, audit, body.name, body.role, body.password, who.name)

    @app.patch("/api/users/{user_id}", response_model=shapes.User, tags=["people"], summary="Change a role, or close or reopen an account")
    def change_user(user_id: int, body: shapes.UserChange, who: Manager) -> dict:
        if user_id == who.id:
            raise review.Refused(409, "somebody else has to change your own account")
        change = body.model_dump(exclude_none=True)
        with db.write() as con:
            if change and not con.execute(f"UPDATE users SET {', '.join(f'{k} = ?' for k in change)} WHERE id = ?", [*change.values(), user_id]).rowcount:
                raise review.Refused(404, "no such person")
            if change.get("active") is False or "role" in change:
                con.execute("DELETE FROM sessions WHERE user_id = ?", [user_id])
            row = con.execute("SELECT id, name, role, active, created_at FROM users WHERE id = ?", [user_id]).fetchone()
            if row is None:
                raise review.Refused(404, "no such person")
            audit.add(con, who.name, "account changed", row["name"], **change)
        return dict(row)

    @app.get("/api/projects", response_model=list[shapes.Project], tags=["projects"], summary="The projects Secant may read, with their last run")
    def list_projects(_: Reader) -> list[dict]:
        with db.read() as con:
            last = {r["project_id"]: dict(r) for r in con.execute(f"{_RUN} WHERE r.id IN (SELECT MAX(id) FROM runs GROUP BY project_id)")}
            return [dict(id=p["id"], name=p["name"], added_at=p["added_at"], last_run=last.get(p["id"]))
                    for p in con.execute("SELECT id, name, added_at, file FROM projects ORDER BY name") if handed_in.is_live(p["file"])]

    @app.post("/api/projects", response_model=shapes.Project, status_code=201, tags=["projects"], summary="Let Secant read a project")
    def add_project(body: shapes.NewProject, who: Manager) -> dict:
        return dict(new_project(db, audit, body.file, who.name), last_run=None)

    # runs -----------------------------------------------------------------------------------------------------------------------------
    @app.post("/api/projects/{project_id}/check", response_model=shapes.Run, status_code=202, tags=["runs"], summary="Look at one business day of a project")
    def start_check(project_id: int, body: shapes.CheckRequest, who: Checker) -> dict:
        return one_run(runner.check(project_id, str(body.day) if body.day else None, who))

    def one_run(run_id: int) -> dict:
        with db.read() as con:
            row = con.execute(f"{_RUN} WHERE r.id = ?", [run_id]).fetchone()
        if row is None:
            raise review.Refused(404, "no such run")
        return dict(row)

    @app.get("/api/examples", response_model=list[shapes.Example], tags=["runs"], summary="Practice incidents that come with Secant")
    def list_examples(_: Reader) -> list[dict]:
        return handed_in.examples()

    @app.post("/api/examples/{name}", response_model=shapes.Run, status_code=202, tags=["runs"], summary="Investigate one practice incident")
    def run_example(name: str, who: Checker) -> dict:
        project, folder = handed_in.example(name)
        return one_run(runner.check(handed_in.project_for(db, audit, project, folder, who.name), None, who))

    @app.post("/api/uploads", response_model=shapes.Run, status_code=202, tags=["runs"], summary="Investigate files handed in: any incident, in any format")
    def upload(body: shapes.Upload, who: Checker) -> dict:
        folder = handed_in.save(settings.data, [(f.path, f.content) for f in body.files])
        return one_run(runner.check(handed_in.project_for(db, audit, f"upload-{folder.name}", folder, who.name), None, who))

    @app.post("/api/intake", response_model=shapes.Intake, status_code=201, tags=["runs"], summary="Open an intake: files come one by one, then the investigation starts")
    def open_intake(who: Checker) -> dict:
        return dict(id=intakes.open(who), largest_file=LARGEST_FILE, most_bytes=MOST_BYTES, most_files=handed_in.MOST_FILES)

    @app.put("/api/intake/{intake_id}/files", response_model=shapes.TakenFile, status_code=201, tags=["runs"], summary="One file as it is, in the body; the answer says what it is and whether Secant can read it")
    async def take_file(intake_id: str, path: Annotated[str, Query(min_length=1, max_length=260)], request: Request, who: Checker) -> dict:
        return await intakes.take(who, intake_id, path, int(request.headers.get("content-length", "0")), request.stream())

    @app.delete("/api/intake/{intake_id}/files", status_code=204, tags=["runs"], summary="Take one file out again")
    def drop_file(intake_id: str, path: Annotated[str, Query(min_length=1, max_length=260)], who: Checker) -> None:
        intakes.drop(who, intake_id, path)

    @app.post("/api/intake/{intake_id}/start", response_model=shapes.Run, status_code=202, tags=["runs"], summary="Investigate what was handed in, with a description in one's own words if there is one")
    def start_intake(intake_id: str, body: shapes.Described, who: Checker) -> dict:
        folder = intakes.close(who, intake_id, body.description)
        return one_run(runner.check(handed_in.project_for(db, audit, f"upload-{folder.name}", folder, who.name), None, who))

    @app.get("/api/runs", response_model=list[shapes.Run], tags=["runs"], summary="Runs, the newest first")
    def list_runs(_: Reader, state: shapes.RunState | None = None, limit: Annotated[int, Query(ge=1, le=500)] = 100) -> list[dict]:
        with db.read() as con:
            return [dict(r) for r in con.execute(f"{_RUN} WHERE ? IS NULL OR r.state = ? ORDER BY r.id DESC LIMIT ?", [state, state, limit])]

    @app.get("/api/runs/{run_id}", response_model=shapes.Run, tags=["runs"], summary="How a run stands")
    def read_run(run_id: int, _: Reader) -> dict:
        return one_run(run_id)

    @app.get("/api/runs/{run_id}/breakdown", response_model=shapes.Breakdown, tags=["runs"], summary="What Secant took from the evidence before it judged anything: files, timeline, parts, readings, assumptions and gaps")
    def read_breakdown(run_id: int, _: Reader) -> dict:
        one_run(run_id)
        found = breakdown.read(settings.data, run_id)
        if found is None:
            raise review.Refused(404, "nothing was kept about the evidence of this run")
        return found

    @app.get("/api/runs/{run_id}/events", response_class=StreamingResponse, tags=["runs"], summary="Every step of a run, live (server-sent events)")
    async def follow_run(run_id: int, _: Reader, after: Annotated[int, Query(ge=0)] = 0, last_event_id: Annotated[int | None, Header()] = None) -> StreamingResponse:
        await run_in_threadpool(one_run, run_id)

        def news(since: int) -> tuple[list[sqlite3.Row], dict]:
            state = one_run(run_id)  # read first: a run that ended has written its last step
            with db.read() as con:
                return con.execute("SELECT id, at, stage, detail FROM events WHERE run_id = ? AND id > ? ORDER BY id", [run_id, since]).fetchall(), state

        async def stream() -> AsyncIterator[str]:
            last, quiet = last_event_id or after, 0
            while True:
                rows, run = await run_in_threadpool(news, last)
                for r in rows:
                    last = r["id"]
                    yield f"id: {last}\ndata: {json.dumps(dict(id=last, at=r['at'], stage=r['stage'], detail=json.loads(r['detail'])))}\n\n"
                if run["state"] not in ("queued", "running"):
                    yield f"event: end\ndata: {json.dumps(shapes.Run(**{k: run[k] for k in shapes.Run.model_fields}).model_dump())}\n\n"
                    return
                quiet = 0 if rows else quiet + 1
                if quiet % 40 == 39:
                    yield ": still working\n\n"
                await asyncio.sleep(0.25)
        return StreamingResponse(stream(), media_type="text/event-stream")

    # servers and their signals --------------------------------------------------------------------------------------------------------
    servers = app.state.servers = assets.Assets(db, readings, audit)

    @app.get("/api/assets", response_model=list[shapes.Asset], tags=["signals"], summary="The servers that send readings, with their newest ones")
    def list_assets(_: Reader) -> list[dict]:
        return servers.all()

    @app.post("/api/assets", response_model=shapes.NewKey, status_code=201, tags=["signals"], summary="Add a server; the answer holds the key for its collector, once")
    def add_asset(body: shapes.NewAsset, who: Manager) -> dict:
        return servers.add(body.name, body.kind, body.note, who)

    @app.post("/api/assets/{asset_id}/key", response_model=shapes.NewKey, tags=["signals"], summary="A new key for its collector; the old one stops working at once")
    def renew_key(asset_id: int, who: Manager) -> dict:
        return servers.renew(asset_id, who)

    @app.put("/api/assets/{asset_id}/uses", response_model=shapes.Asset, tags=["signals"], summary="Which servers it needs to do its work")
    def link_asset(asset_id: int, body: shapes.Uses, who: Manager) -> dict:
        return servers.link(asset_id, body.uses, who)

    @app.delete("/api/assets/{asset_id}", status_code=204, tags=["signals"], summary="Stop watching a server. What was found about it stays")
    def retire_asset(asset_id: int, who: Manager) -> None:
        servers.retire(asset_id, who)

    @app.get("/api/assets/{asset_id}/readings", response_model=shapes.Courses, tags=["signals"], summary="How its readings went")
    def read_courses(asset_id: int, _: Reader, hours: Annotated[float, Query(gt=0, le=168)] = 1) -> dict:
        return servers.courses(asset_id, hours)

    @app.get("/api/signals", response_model=list[shapes.ServerSignal], tags=["signals"], summary="What was unusual on a server, the newest first")
    def list_signals(_: Reader, open: bool = False, limit: Annotated[int, Query(ge=1, le=500)] = 100) -> list[dict]:
        return servers.signals(open, limit)

    @app.post("/api/signals/{signal_id}/investigate", response_model=shapes.Run, status_code=202, tags=["signals"], summary="Investigate the readings around a signal")
    def investigate_signal(signal_id: int, who: Checker) -> dict:
        return one_run(watch.investigate(signal_id, who))

    @app.post("/api/collect", response_model=shapes.Taken, tags=["signals"], summary="Readings from the collector of one server, which signs in with its own key")
    def collect(body: shapes.Collected, authorization: Annotated[str, Header()] = "") -> dict:
        return servers.collect(authorization.removeprefix("Bearer ").strip(), [(r.measure, r.at, r.value) for r in body.readings])

    # incidents ------------------------------------------------------------------------------------------------------------------------
    @app.get("/api/incidents", response_model=list[shapes.IncidentLine], tags=["incidents"], summary="Incidents, the newest first")
    def list_incidents(_: Reader, status: shapes.Status | None = None, limit: Annotated[int, Query(ge=1, le=500)] = 100) -> list[dict]:
        with db.read() as con:
            return [dict(r) for r in con.execute(f"{_INCIDENT} WHERE ? IS NULL OR i.status = ? ORDER BY i.updated_at DESC LIMIT ?", [status, status, limit])]

    @app.get("/api/incidents/{incident_id}", response_model=shapes.Incident, tags=["incidents"], summary="One incident with everything a reviewer needs")
    def read_incident(incident_id: str, _: Reader, version: Annotated[int | None, Query(ge=1)] = None) -> dict:
        with db.read() as con:
            row, package = review.package_of(con, incident_id, version)
            line = dict(con.execute(f"{_INCIDENT} WHERE i.id = ?", [incident_id]).fetchone())
            versions = [r[0] for r in con.execute("SELECT version FROM packages WHERE incident_id = ? ORDER BY version", [incident_id])]
            decisions = [dict(r) for r in con.execute("SELECT d.*, u.name AS reviewer FROM decisions d JOIN users u ON u.id = d.user_id WHERE incident_id = ? ORDER BY d.id", [incident_id])]
            after = [dict(r, checks=json.loads(r["report"])["checks"]) for r in con.execute("SELECT * FROM verifications WHERE incident_id = ? ORDER BY run_id", [incident_id])]
            court = package.court or {}
            similar = knowledge.search(con, f"{package.diagnosis.root_cause_summary} {court.get('domain') or ''} {package.diagnosis.symptom_summary}", 4, leave_out=incident_id)
        needed, blocked = review.must_open(package), review.obstacle(package)
        for e in court.get("evidence") or []:
            e["detail"] = None
        with db.read() as con:
            file = con.execute("SELECT file FROM projects WHERE id = ?", [line["project_id"]]).fetchone()[0]
        return dict(line, live=handed_in.is_live(file), shown_version=row["version"], versions=versions, run_id=row["run_id"], package=package, picture=json.loads(row["picture"]),
                    must_open=needed, obstacle=blocked, decisions=decisions, checks_after=after, similar=similar)

    @app.get("/api/incidents/{incident_id}/evidence/{evidence_id}", response_model=shapes.Evidence, tags=["incidents"], summary="One piece of evidence, word for word")
    def read_evidence(incident_id: str, evidence_id: str, who: Reader, version: Annotated[int | None, Query(ge=1)] = None,
                      x_review_ticket: Annotated[str | None, Header(max_length=80)] = None) -> dict:
        with db.write() if x_review_ticket else db.read() as con:
            record = review.evidence(con, who, incident_id, version, evidence_id, x_review_ticket)
            if x_review_ticket:
                audit.add(con, who.name, "evidence opened", incident_id, evidence=evidence_id)
        return record

    @app.get("/api/incidents/{incident_id}/desk", response_model=shapes.Desk, tags=["desk"], summary="Who looks after an incident, what people say about it, and what belongs to it")
    def read_desk(incident_id: str, _: Reader) -> dict:
        with db.read() as con:
            return desk.read(con, incident_id)

    @app.put("/api/incidents/{incident_id}/owner", response_model=shapes.Desk, tags=["desk"], summary="Give the incident to somebody, or to nobody")
    def give(incident_id: str, body: shapes.NewOwner, who: Checker) -> dict:
        with db.write() as con:
            if desk.hand_over(con, who, incident_id, body.owner):
                audit.add(con, who.name, "owner set", incident_id, owner=body.owner)
            return desk.read(con, incident_id)

    @app.post("/api/incidents/{incident_id}/comments", response_model=shapes.Desk, status_code=201, tags=["desk"], summary="Write a comment. It stays as it was written")
    def write_comment(incident_id: str, body: shapes.NewComment, who: Checker) -> dict:
        with db.write() as con:
            desk.comment(con, who, incident_id, body.text)
            audit.add(con, who.name, "comment written", incident_id)
            return desk.read(con, incident_id)

    @app.post("/api/incidents/{incident_id}/links", response_model=shapes.Desk, status_code=201, tags=["desk"], summary="Link another incident, by its number")
    def link_incident(incident_id: str, body: shapes.NewLink, who: Checker) -> dict:
        with db.write() as con:
            desk.link(con, who, incident_id, body.other, body.kind)
            audit.add(con, who.name, "incidents linked", incident_id, other=body.other, kind=body.kind)
            return desk.read(con, incident_id)

    @app.delete("/api/incidents/{incident_id}/links/{link_id}", response_model=shapes.Desk, tags=["desk"], summary="Take a link off")
    def unlink_incident(incident_id: str, link_id: int, who: Checker) -> dict:
        with db.write() as con:
            desk.unlink(con, incident_id, link_id)
            audit.add(con, who.name, "link taken off", incident_id, link=link_id)
            return desk.read(con, incident_id)

    @app.get("/api/notifications", response_model=shapes.Notes, tags=["desk"], summary="What happened to incidents one owns or wrote about")
    def read_notes(who: Reader, limit: Annotated[int, Query(ge=1, le=100)] = 20) -> dict:
        with db.read() as con:
            return desk.notes(con, who, limit)

    @app.post("/api/notifications/read", response_model=shapes.Notes, tags=["desk"], summary="Mark them as read, up to the one named")
    def notes_seen(body: shapes.SeenNotes, who: Reader) -> dict:
        with db.write() as con:
            desk.seen(con, who, body.upto)
            return desk.notes(con, who, 20)

    @app.get("/api/incidents/{incident_id}/without", response_model=shapes.Without, tags=["incidents"], summary="What Secant would have said if one source had been missing")
    def read_without(incident_id: str, _: Reader, version: Annotated[int | None, Query(ge=1)] = None) -> dict:
        return less.read(incident_id, version)

    @app.post("/api/incidents/{incident_id}/without", response_model=shapes.Without, status_code=202, tags=["incidents"], summary="Ask the engine again on copies of the evidence, each time with one source left out")
    def start_without(incident_id: str, who: Checker, version: Annotated[int | None, Query(ge=1)] = None) -> dict:
        begun = less.start(incident_id, version)
        with db.write() as con:
            audit.add(con, who.name, "asked again with less evidence", incident_id, version=begun["version"])
        return begun

    @app.get("/api/incidents/{incident_id}/trace", response_model=ReasoningTrace, tags=["incidents"], summary="Every step of the investigation, hash-chained")
    def read_trace(incident_id: str, _: Reader, version: Annotated[int | None, Query(ge=1)] = None) -> ReasoningTrace:
        with db.read() as con:
            return ReasoningTrace.model_validate_json(review.package_of(con, incident_id, version)[0]["trace"])

    @app.get("/api/incidents/{incident_id}/report.{form}", response_class=Response, tags=["incidents"], summary="The approval package as one file: json, or html for reading offline")
    def download(incident_id: str, form: str, who: Reader, version: Annotated[int | None, Query(ge=1)] = None) -> Response:
        if form not in ("json", "html"):
            raise review.Refused(404, "json or html")
        with db.write() as con:
            row, package = review.package_of(con, incident_id, version)
            audit.add(con, who.name, "package downloaded", incident_id, version=row["version"], form=form)
        store = {k: EvidenceRecord.model_validate(v) for k, v in json.loads(row["evidence"]).items()}
        name = {"content-disposition": f'attachment; filename="{incident_id}-v{row["version"]}.{form}"'}
        return HTMLResponse(render_approval_html(package, store), headers=name) if form == "html" else Response(package.model_dump_json(indent=2), media_type="application/json", headers=name)

    @app.post("/api/incidents/{incident_id}/review", response_model=shapes.Review, status_code=201, tags=["approval"], summary="Start a review: returns a ticket that works once")
    def start_review(incident_id: str, who: Decider) -> dict:
        with db.write() as con:
            ticket = review.start(con, who, incident_id, settings.review_minutes)
            audit.add(con, who.name, "review started", incident_id, version=ticket["version"])
        return ticket

    @app.post("/api/incidents/{incident_id}/decision", response_model=shapes.Decided, status_code=201, tags=["approval"], summary="Approve, reject or send back exactly what was read")
    def decide(incident_id: str, body: shapes.Decision, who: Decider) -> dict:
        try:
            with db.write() as con:
                record = review.decide(con, who, incident_id, body.ticket, body.decision, body.reason, body.plan_hash)
                audit.add(con, who.name, f"decided: {body.decision}", incident_id, plan_hash=body.plan_hash, reason=record["reason"])
                desk.tell(con, incident_id, f"{who.name} decided: {review.STATUS[body.decision].replace('_', ' ')}.", who.id)
                knowledge.remember(con, incident_id, review.package_of(con, incident_id)[1], f"Decision: {review.STATUS[body.decision].replace('_', ' ')}. {record['reason']}")
        except sqlite3.IntegrityError as exc:
            raise review.Refused(409, "somebody else decided on this version a moment ago") from exc
        return record

    @app.post("/api/incidents/{incident_id}/verify", response_model=shapes.Run, status_code=202, tags=["approval"], summary="After a person carried out the plan: run the planned checks on the day again")
    def start_verify(incident_id: str, who: Checker) -> dict:
        return one_run(runner.verify(incident_id, who))

    # the rest -------------------------------------------------------------------------------------------------------------------------
    @app.get("/api/knowledge", response_model=list[shapes.Found], tags=["knowledge"], summary="Search the playbooks and every decided incident")
    def find(_: Reader, q: Annotated[str, Query(min_length=2, max_length=300)], limit: Annotated[int, Query(ge=1, le=20)] = 8) -> list[dict]:
        with db.read() as con:
            return knowledge.search(con, q, limit)

    @app.get("/api/benchmarks", response_model=shapes.Benchmarks, tags=["knowledge"], summary="What was measured on built and on public failures")
    def read_benchmarks(_: Reader) -> dict:
        if not MEASURED.is_file():
            raise review.Refused(404, "this copy of Secant comes without its measured results")
        return json.loads(MEASURED.read_text(encoding="utf-8"))

    @app.get("/api/benchmarks/more", response_model=shapes.MoreBenchmarks, tags=["knowledge"], summary="Versions, ways to notice, speed and language models, side by side")
    def read_more_benchmarks(_: Reader) -> dict:
        return measured.more()

    @app.get("/api/audit", response_model=shapes.AuditPage, tags=["audit"], summary="Who did what, and whether the log is whole")
    def read_audit(_: Manager, before: Annotated[int | None, Query(ge=1)] = None, limit: Annotated[int, Query(ge=1, le=500)] = 100, words: Annotated[str, Query(max_length=100)] = "",
                   who: Annotated[str, Query(max_length=80)] = "", action: Annotated[str, Query(max_length=80)] = "", since: datetime | None = None, until: datetime | None = None) -> dict:
        with db.read() as con:
            return dict(first_broken_line=audit.first_broken_line(con), **find_lines(con, before, limit, words, who, action, since, until))

    @app.get("/api/health", response_model=shapes.Health, tags=["audit"], summary="Is the service up")
    def health() -> dict:
        with db.read() as con:
            waiting = con.execute("SELECT COUNT(*) FROM runs WHERE state IN ('queued', 'running')").fetchone()[0]
        return dict(ok=True, database_version=db.version, level=settings.level, runs_waiting=waiting)

    app.state.allowed = allowed
    if extra:
        extra(app)
    if WEB.is_dir():
        app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
    return app


def new_user(db: Database, audit: AuditLog, name: str, role: str, password: str, by: str) -> dict:
    try:
        with db.write() as con:
            con.execute("INSERT INTO users (name, role, password, created_at) VALUES (?, ?, ?, ?)", [name, role, hash_password(password), now()])
            audit.add(con, by, "account created", name, role=role)
            return dict(con.execute("SELECT id, name, role, active, created_at FROM users WHERE name = ?", [name]).fetchone())
    except sqlite3.IntegrityError as exc:
        raise review.Refused(409, "this name is taken") from exc


def new_project(db: Database, audit: AuditLog, file: str, by: str) -> dict:
    project = load_project(file)
    where = Path(file).resolve()
    where = where / "secant.yaml" if where.is_dir() else where
    try:
        with db.write() as con:
            con.execute("INSERT INTO projects (name, file, added_by, added_at) VALUES (?, ?, (SELECT id FROM users WHERE name = ?), ?)", [project.name, str(where), by, now()])
            audit.add(con, by, "project added", project.name)
            return dict(con.execute("SELECT id, name, added_at FROM projects WHERE name = ?", [project.name]).fetchone())
    except sqlite3.IntegrityError as exc:
        raise review.Refused(409, "a project with this name is already here") from exc


def _only_one(file: Path) -> sqlite3.Connection:
    """Two services on one folder would each take the other's runs for abandoned. The system lets go of the lock when a process dies."""
    con = sqlite3.connect(file, timeout=0, isolation_level=None, check_same_thread=False)
    try:
        con.execute("BEGIN EXCLUSIVE")
    except sqlite3.OperationalError as exc:
        con.close()
        raise RuntimeError(f"another Secant service already uses {file.parent}") from exc
    return con


def _name_problems(app: FastAPI) -> None:
    """Every refusal has the same shape and says in plain words what to do."""
    def answer(status: int, why: str, request: Request) -> JSONResponse:
        return _problem(status, why, request.state.reference)
    app.add_exception_handler(Denied, lambda r, e: answer(e.status, e.why, r))
    app.add_exception_handler(review.Refused, lambda r, e: answer(e.status, e.why, r))
    app.add_exception_handler(ProjectError, lambda r, e: answer(422, str(e), r))
    app.add_exception_handler(HTTPException, lambda r, e: answer(e.status_code, str(e.detail), r))
    app.add_exception_handler(RequestValidationError, lambda r, e: answer(422, "; ".join(f"{'.'.join(map(str, x['loc'][1:])) or 'body'}: {x['msg']}" for x in e.errors()), r))
    app.add_exception_handler(OverflowError, lambda r, e: answer(422, "a number in this request is larger than anything here", r))  # SQLite counts to 2**63
