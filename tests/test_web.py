"""The console and the offline page: every request exists in the API, both use the same words, and nothing from the platform can become markup."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from report import words
from schemas.court_package import SuspectRecord
from service.app import create_app
from service.settings import Settings

ROOT = Path(__file__).resolve().parent.parent
WEB, ENGINE = ROOT / "web", ROOT / "secant_court"
MODULES = sorted((WEB / "js").glob("*.js"))
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node is not installed")

CALLS = """
const seen = [];
globalThis.fetch = async (url, o) => { seen.push({ method: o.method, url, body: o.body ? JSON.parse(o.body) : null, headers: Object.keys(o.headers) }); return { status: 200, ok: true, json: async () => ({ csrf: "x" }) }; };
globalThis.EventSource = class { constructor(url) { seen.push({ method: "GET", url, body: null, headers: [] }); } addEventListener() {} close() {} };
const { api, reportFile, follow } = await import(FILE);
for (const [name, args] of Object.entries(ARGS)) await api[name](...args);
follow(7, () => {}, () => {}, () => {})();
for (const form of ["html", "json"]) seen.push({ method: "GET", url: reportFile("shop-1", 2, form), body: null, headers: [] });
console.log(JSON.stringify({ seen, names: Object.keys(api) }));
"""
ARGS = dict(me=[], signIn=["ann", "secret"], signOut=[], changePassword=["old", "new"], users=[], addUser=[dict(name="ann", role="viewer", password="x")], changeUser=[3, dict(active=False)], projects=[],
            addProject=["shop/secant.yaml"], check=[1, "2026-12-21"], run=[1], incidents=["waiting"], incident=["shop-1", 2], evidence=["shop-1", "E1", 2, "ticket"], trace=["shop-1", 2],
            startReview=["shop-1"], decide=["shop-1", dict(ticket="t", decision="approve", reason="fits", plan_hash="h")], verify=["shop-1"], search=["late file"], audit=[5], health=[],
            examples=[], runExample=["full_03_sql_error"], upload=[[dict(path="alert.json", content="e30=")]])


def _node(script: str) -> dict:
    done = subprocess.run([NODE, "--input-type=module", "-"], input=script, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def _uri(name: str) -> str:
    return json.dumps((WEB / "js" / name).as_uri())


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    return create_app(Settings(data=tmp_path_factory.mktemp("data"), hosts=["localhost"], level=2))


@needs_node
def test_every_request_of_the_console_is_one_the_api_answers(app):
    schema = app.openapi()
    said = _node(CALLS.replace("FILE", _uri("api.js")).replace("ARGS", json.dumps(ARGS)))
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
    assert offered == used, f"never used by the console: {sorted(offered - used)}"


@needs_node
def test_the_console_and_the_offline_page_use_the_same_words():
    names = ("VERDICT", "BAND", "SEVERITY", "SUSPECT", "OUTCOME", "RECORD", "DECISION")
    ids = ["change:c1", "change:c2", "change:c9", "api:rates.example", "service:asia-south1", "access:svc-load", "rule:net", "table:raw", "job:load"]
    changes = {"change:c1": dict(commit="0123456789abcdef", file="a.sql", target="a", summary="x"), "change:c2": dict(commit="0123456789abcdef", file="b.sql", target="b", summary="y")}
    chances, amounts, texts = [0.001, 0.05, 0.415, 0.994, 0.999], [3, 1234.5, -0.3, 1000000, 24.6], ["the API x", "raw_orders is late", "change c1: a", "Undo", ""]
    verdicts, times = [(v, b) for v in words.VERDICT for b in words.BAND], ["2026-12-21T01:30:00", "2026-12-08"]
    cases = [(dict(root="a", causes=["a", "b"], verdict=v, band=b), i, s) for v in ("ROOT_CAUSE", "LIKELY_CAUSE") for b in words.BAND for i in "abc" for s in words.SUSPECT]
    domains, said = ["5 Authentication, permissions", "unclassified: generic fallback playbook", None], "Court: undoing change c1 and change:c2 moves it. [E3, E4]"
    script = f"""const w = await import({_uri("words.js")});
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


def test_pages_are_built_from_nodes_and_never_from_text():
    for module in MODULES:
        text = module.read_text(encoding="utf-8")
        assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function|javascript:|\bstyle:|https?://(?!www\.w3\.org)", text), module.name
    page = (WEB / "index.html").read_text(encoding="utf-8")
    assert not re.search(r"<style|style=|\son\w+=|<script(?![^>]*\ssrc=)|https?://", page)
    assert not re.search(r"@import|url\((?!['\"]?data:)|https?://", (WEB / "style.css").read_text(encoding="utf-8"))


def test_every_import_exists_and_is_used():
    offers = {m.name: set(re.findall(r"export (?:const|let|function|async function|class) (\w+)", m.read_text(encoding="utf-8"))) for m in MODULES}
    for module in MODULES:
        text = module.read_text(encoding="utf-8")
        for names, source in re.findall(r'import \{([^}]+)\} from "\./([\w.]+)"', text):
            for name in filter(None, (n.strip() for n in names.split(","))):
                assert name in offers[source], f"{module.name} imports {name}, which {source} does not have"
                assert len(re.findall(rf"\b{name}\b", text)) > 1, f"{module.name} imports {name} and never uses it"
    everything = "\n".join(m.read_text(encoding="utf-8") for m in MODULES)
    idle = {f"{module}: {name}" for module, names in offers.items() for name in names if len(re.findall(rf"\b{name}\b", everything)) < 2}
    assert not idle, "exported and never used"


@needs_node
@pytest.mark.parametrize("module", MODULES, ids=lambda m: m.name)
def test_modules_parse(module):
    done = subprocess.run([NODE, "--check", str(module)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_the_pages_are_served_with_the_right_type_and_a_strict_policy(app):
    with TestClient(app, base_url="http://localhost") as browser:
        for path, kind in {"/": "text/html", "/style.css": "text/css", "/favicon.svg": "image/svg+xml", **{f"/js/{m.name}": "text/javascript" for m in MODULES}}.items():
            answer = browser.get(path)
            assert answer.status_code == 200 and answer.headers["content-type"].startswith(kind), path
            policy = answer.headers["content-security-policy"]
            assert "default-src 'none'" in policy and "unsafe" not in policy and answer.headers["x-content-type-options"] == "nosniff"
