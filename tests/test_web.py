"""The console and the offline page: every request exists in the API, both use the same words, and nothing from the platform can become markup."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from report import words
from schemas import approval_package, court_package, evidence, reasoning_trace
from schemas.court_package import SuspectRecord
from service import shapes
from service.app import create_app
from service.settings import Settings

ROOT = Path(__file__).resolve().parent.parent
WEB, SRC, ENGINE = ROOT / "web", ROOT / "frontend" / "src", ROOT / "secant_court"
SOURCES = sorted([*SRC.rglob("*.ts"), *SRC.rglob("*.tsx")])
NODE = shutil.which("node")
READS_TYPES = NODE is not None and subprocess.run([NODE, "-p", "process.features.typescript"], capture_output=True, text=True).stdout.strip() in ("strip", "transform")
needs_node = pytest.mark.skipif(not READS_TYPES, reason="needs node 22.18 or newer, which reads TypeScript")

CALLS = """
const seen = [];
globalThis.fetch = async (url, o) => { seen.push({ method: o.method, url, body: o.body ? JSON.parse(o.body) : null, headers: Object.keys(o.headers) }); return { status: 200, ok: true, headers: {}, json: async () => ({ csrf: "x" }) }; };
globalThis.EventSource = class { constructor(url) { seen.push({ method: "GET", url, body: null, headers: [] }); } addEventListener() {} close() {} };
const { api, reportFile, follow } = await import(FILE);
for (const [name, args] of Object.entries(ARGS)) await api[name](...args);
follow(7, () => {}, () => {}, () => {})();
for (const form of ["html", "json"]) seen.push({ method: "GET", url: reportFile("shop-1", 2, form), body: null, headers: [] });
console.log(JSON.stringify({ seen, names: Object.keys(api) }));
"""
ARGS = dict(me=[], signIn=["ann", "secret"], signOut=[], changePassword=["old", "new"], users=[], addUser=[dict(name="ann", role="viewer", password="x")], changeUser=[3, dict(active=False)], projects=[], runs=["incident", 20], benchmarks=[],
            addProject=["shop/secant.yaml"], check=[1, "2026-12-21"], run=[1], incidents=["waiting"], incident=["shop-1", 2], evidence=["shop-1", "E1", 2, "ticket"], trace=["shop-1", 2],
            startReview=["shop-1"], decide=["shop-1", dict(ticket="t", decision="approve", reason="fits", plan_hash="h")], verify=["shop-1"], search=["late file"], audit=[dict(words="shop", who="ida", action="owner set", since="2026-12-28T00:00:00Z", until="2026-12-29T00:00:00Z"), 5], health=[],
            examples=[], runExample=["full_03_sql_error"], upload=[[dict(path="alert.json", content="e30=")]],
            openIntake=[], handIn=["a1", "logs/app.log", "{}"], takeBack=["a1", "logs/app.log"], startIntake=["a1", "Orders stopped at 9."], breakdown=[1],
            assets=[], addAsset=[dict(name="web-1", kind="server", note="")], renewKey=[1], linkAsset=[1, [2]], retireAsset=[1], courses=[1, 6], serverSignals=[20], investigateSignal=[1], without=["a", 1], askWithout=["a", 1], moreBenchmarks=[],
            desk=["a"], giveTo=["a", "ann"], comment=["a", "Looks right."], linkIncident=["a", "INC-2026-000002", "related"], unlinkIncident=["a", 3], notes=[], notesSeen=[4])
NOT_FOR_PEOPLE = {("post", "/api/collect")}  # only the collectors on the servers call it


def _node(script: str) -> dict:
    done = subprocess.run([NODE, "--input-type=module", "-"], input=script, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def _uri(name: str) -> str:
    return json.dumps((SRC / name).as_uri())


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    return create_app(Settings(data=tmp_path_factory.mktemp("data"), hosts=["localhost"], level=2))


@needs_node
def test_every_request_of_the_console_is_one_the_api_answers(app):
    schema = app.openapi()
    said = _node(CALLS.replace("FILE", _uri("services/api.ts")).replace("ARGS", json.dumps(ARGS)))
    assert set(said["names"]) == set(ARGS), "a new request needs its example here"
    used = set()
    for call in said["seen"]:
        path, _, query = call["url"].partition("?")
        route = next(r for r in schema["paths"] if re.fullmatch(re.sub(r"\\{\w+\\}|\{\w+\}", "[^/]+", re.escape(r).replace(r"\{", "{").replace(r"\}", "}")), path))
        operation = schema["paths"][route][call["method"].lower()]
        used.add((call["method"].lower(), route))
        known = {p["name"].lower() for p in operation.get("parameters", [])}
        assert {part.split("=")[0] for part in query.split("&") if part} <= known, call
        assert "x-csrf-token" in call["headers"] or call["method"] == "GET", call
        assert {k for k in call["headers"] if k == "x-review-ticket"} <= known
        if body := operation.get("requestBody"):
            shape = body["content"]["application/json"]["schema"]
            shape = schema["components"]["schemas"][shape["$ref"].split("/")[-1]] if "$ref" in shape else shape
            assert set(shape.get("required", [])) <= set(call["body"] or {}) <= set(shape["properties"]), call
    offered = {(method, route) for route, methods in schema["paths"].items() for method in methods}
    assert offered - NOT_FOR_PEOPLE == used, f"never used by the console: {sorted(offered - NOT_FOR_PEOPLE - used)}"


@needs_node
def test_the_console_and_the_offline_page_use_the_same_words():
    names = ("VERDICT", "BAND", "SEVERITY", "SUSPECT", "OUTCOME", "RECORD", "DECISION")
    ids = ["change:c1", "change:c2", "change:c9", "api:rates.example", "service:asia-south1", "access:svc-load", "rule:net", "table:raw", "job:load"]
    changes = {"change:c1": dict(commit="0123456789abcdef", file="a.sql", target="a", summary="x"), "change:c2": dict(commit="0123456789abcdef", file="b.sql", target="b", summary="y")}
    chances, amounts, texts = [0.001, 0.05, 0.415, 0.994, 0.999], [3, 1234.5, -0.3, 1000000, 24.6], ["the API x", "raw_orders is late", "change c1: a", "Undo", ""]
    verdicts, times = [(v, b) for v in words.VERDICT for b in words.BAND], ["2026-12-21T01:30:00", "2026-12-08"]
    cases = [(dict(root="a", causes=["a", "b"], verdict=v, band=b), i, s) for v in ("ROOT_CAUSE", "LIKELY_CAUSE") for b in words.BAND for i in "abc" for s in words.SUSPECT]
    domains, said = ["5 Authentication, permissions", "unclassified: generic fallback playbook", None], "Court: undoing change c1 and change:c2 moves it. [E3, E4]"
    script = f"""const w = await import({_uri("lib/words.ts")});
    const changes = {json.dumps([dict(c, id=k) for k, c in changes.items()])}, ids = {json.dumps(ids)};
    console.log(JSON.stringify({{
      maps: Object.fromEntries({json.dumps(names)}.map((n) => [n, w[n]])), tests: Object.fromEntries(Object.entries(w.TESTS).map(([k, v]) => [k, v[1]])), rank: w.RANK,
      named: ids.map((i) => w.nameOf(i, changes)), chances: {json.dumps(chances)}.map(w.chance), amounts: {json.dumps(amounts)}.map(w.amount), sentences: {json.dumps(texts)}.map(w.sentence),
      findings: {json.dumps(verdicts)}.map(([v, b]) => w.finding(v, b)), days: {json.dumps(times)}.map((t) => w.day(t)), clock: w.moment("2026-12-21T01:30:00"), kinds: {json.dumps(domains)}.map(w.kindOf),
      plain: w.sentence(w.plain({json.dumps(said)}, ids, changes)), metric: w.metric("dashboard:net_total"), listed: w.list(["a", "b", "c"]),
      standings: {json.dumps(cases)}.map(([c, i, s]) => w.standing(i, s, {{ root: c.root, causes: c.causes, answer: c.verdict, band: c.band }})) }}));"""
    js, called = _node(script), words.Names(changes, ids)
    assert js["maps"] == {n: getattr(words, n) for n in names} and js["tests"] == words.TESTS and js["rank"] == list(words.SUSPECT)
    assert js["named"] == [called.of(i) for i in ids]
    assert js["chances"] == [words.chance(p) for p in chances] and js["amounts"] == [words.amount(a) for a in amounts]
    assert js["sentences"] == [words.sentence(t) for t in texts] and js["findings"] == [words.finding(*v) for v in verdicts]
    assert js["days"] == [words.day(t) for t in times] and js["clock"] == words.clock("2026-12-21T01:30:00") and js["kinds"] == [words.kind(d) for d in domains]
    assert js["plain"] == called.say(said) and js["metric"] == words.metric("dashboard:net_total") and js["listed"] == words.listed(["a", "b", "c"])
    assert js["standings"] == [words.standing(*c) for c in cases] and {"Best lead", "Most likely", "Cause", "Possible", "Needed as well"} <= set(js["standings"])


def test_every_code_the_engine_uses_has_words():
    source = "\n".join(p.read_text(encoding="utf-8") for p in ENGINE.glob("*.py"))
    assert set(re.findall(r'"(T\d+[a-z]?|LINK)"', source)) <= set(words.TESTS)
    assert set(re.findall(r'cite\("(\w+)"', source)) <= set(words.RECORD)
    verdicts = SuspectRecord.model_json_schema()["properties"]["verdict"]
    assert set(verdicts.get("enum", words.SUSPECT)) <= set(words.SUSPECT)


def test_nothing_from_the_platform_can_become_markup():
    for module in SOURCES:
        text = module.read_text(encoding="utf-8")
        assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function|javascript:|https?://(?!www\.w3\.org)", text), module.name
    page = (WEB / "index.html").read_text(encoding="utf-8")
    assert not re.search(r"<style|style=|\son\w+=|<script(?![^>]*\ssrc=)|https?://", page)
    for sheet in WEB.glob("assets/*.css"):
        assert not re.search(r"@import|url\((?!['\"]?(?:data:|\./|[\w-]+\.woff2))", sheet.read_text(encoding="utf-8")), sheet.name


def _models() -> dict[str, type[BaseModel]]:
    found = {}
    for module in (court_package, approval_package, reasoning_trace, evidence, shapes):
        found |= {name: kind for name, kind in vars(module).items() if isinstance(kind, type) and issubclass(kind, BaseModel)}
    return found


def test_the_console_knows_only_fields_that_the_service_sends():
    models, text = _models(), (SRC / "types" / "api.ts").read_text(encoding="utf-8")
    compared = set()
    for name, body in re.findall(r"^export interface (\w+)[^{]*\{\n(.*?)^\}", text, re.S | re.M):
        if name in models:
            fields = set(re.findall(r"^  (\w+)\??:", body, re.M))
            assert fields <= set(models[name].model_fields), f"{name}: {sorted(fields - set(models[name].model_fields))}"
            compared.add(name)
    assert {"Incident", "IncidentLine", "Run", "CourtPackage", "Repair", "SuspectRecord", "RemediationRecommendation", "Benchmarks"} <= compared and len(compared) >= 38


def test_the_served_console_was_built_from_these_sources():
    folder, sums = SRC.parent, hashlib.sha256()
    names = [p.relative_to(folder).as_posix() for part in ("src", "public") for p in (folder / part).rglob("*") if p.is_file() and not p.name.endswith(".test.ts")]
    for name in sorted([*names, "index.html", "package-lock.json", "vite.config.ts"]):
        sums.update(name.encode() + b"\0" + (folder / name).read_bytes().replace(b"\r\n", b"\n") + b"\0")
    assert json.loads((WEB / "build.json").read_text(encoding="utf-8"))["sources"] == sums.hexdigest(), "run `npm run build` in frontend/"


def test_the_pages_are_served_with_the_right_type_and_a_strict_policy(app):
    kinds = {".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".json": "application/json", ".txt": "text/plain"}
    with TestClient(app, base_url="http://localhost") as browser:
        for file in [None, *(p for p in WEB.rglob("*") if p.is_file())]:
            answer = browser.get("/" if file is None else f"/{file.relative_to(WEB).as_posix()}")
            assert answer.status_code == 200 and answer.headers["content-type"].startswith(kinds[file.suffix if file else ".html"]), file
            policy = answer.headers["content-security-policy"]
            assert "default-src 'none'" in policy and "unsafe" not in policy and answer.headers["x-content-type-options"] == "nosniff"
