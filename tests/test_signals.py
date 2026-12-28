"""Servers send readings with a key of their own; what is unusual about them is noticed in four ways, never judged, and can be investigated. All readings here are made up by the test."""
from __future__ import annotations

import io
import json
import random
import socket
import sqlite3
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from fastapi.testclient import TestClient

from bench import signals as measured
from service import app as app_module
from service import assets, watching
from service.app import create_app, new_user
from service.database import MIGRATIONS, Database
from service.readings import HOUR, RAW_SECONDS, Readings, thinned
from service.settings import Settings
from service.watching import judge

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "collector"))

import secant_collector  # noqa: E402

PASSWORD = "a-long-test-password"
NOW = 1_798_440_000.0


@pytest.fixture
def office(tmp_path):
    app = create_app(Settings(data=tmp_path / "data", hosts=["localhost", "127.0.0.1"], level=2, signal_seconds=0))
    for name, role in (("ada", "admin"), ("ida", "investigator"), ("vera", "viewer")):
        new_user(app.state.db, app.state.audit, name, role, PASSWORD, "test")

    def browser(name: str) -> TestClient:
        client = TestClient(app, base_url="http://localhost")
        client.headers["X-CSRF-Token"] = client.post("/api/session", json=dict(name=name, password=PASSWORD)).json()["csrf"]
        return client
    browser.app = app
    with TestClient(app, base_url="http://localhost") as nobody:
        browser.nobody = nobody
        yield browser


def _add(client, name: str) -> tuple[int, str]:
    made = client.post("/api/assets", json=dict(name=name))
    assert made.status_code == 201, made.text
    return made.json()["asset"]["id"], made.json()["key"]


def _send(client, key: str, *readings: tuple[str, float, float]):
    return client.post("/api/collect", headers=dict(Authorization=f"Bearer {key}"), json=dict(readings=[dict(measure=m, at=at, value=v) for m, at, v in readings]))


def _course(level: float, now: float = NOW, hours: float = 6, spread: float = 0.05, every: float = 10, seed: int = 1, change=lambda age, v: v) -> list[tuple[float, float]]:
    """A quiet course with some noise; `change` gets how many seconds ago a reading was and what it would have been."""
    rnd, n = random.Random(seed), int(hours * HOUR / every)
    return [(now - (n - i) * every, change((n - i) * every, level * (1 + rnd.gauss(0, spread)))) for i in range(n)]


# noticing ---------------------------------------------------------------------------------------------------------------------------------
def test_quiet_readings_open_nothing():
    for seed in range(40):
        for measure, level in (("cpu", 12), ("mem", 55), ("disk", 61), ("net-in", 90_000), ("load", 0.4), ("latency", 3)):
            assert judge(measure, _course(level, seed=seed), NOW) is None, (measure, seed)


def test_a_reading_that_leaves_its_usual_range_and_stays_out_is_noticed():
    found = judge("cpu", _course(12, change=lambda age, v: v * 6 if age <= 300 else v), NOW)
    assert (found.method, found.severity) == ("usual range", "MEDIUM") and "up from about 12" in found.text and found.usual == pytest.approx(12, abs=1)
    down = judge("net-out", _course(9e6, change=lambda age, v: 0 if age <= 300 else v), NOW)
    assert down.method == "usual range" and "down from about 9.0 MB/s to 0" in down.text


def test_a_short_spike_and_a_change_too_small_to_matter_are_not():
    assert judge("cpu", _course(12, change=lambda age, v: 99 if age == 60 else v), NOW) is None
    assert judge("cpu", _course(2, spread=0.01, change=lambda age, v: 5 if age <= 300 else v), NOW) is None, "from 2 to 5 percent is far out of range and nobody's worry"


def test_an_hour_that_always_looks_like_this_is_no_news():
    night = _course(12, change=lambda age, v: v * 6 if age <= 300 else v)
    assert judge("cpu", night, NOW, [(8, 80), (9, 85), (7, 78)]) is None
    assert judge("cpu", night, NOW, [(8, 80), (9, 85)]) is not None, "two days are no habit"
    assert judge("cpu", night, NOW, [(8, 14), (9, 15), (7, 16)]) is not None


def test_a_limit_counts_whatever_is_usual():
    found = judge("disk", _course(96, spread=0.001), NOW)
    assert (found.method, found.severity) == ("limit", "HIGH") and "96" in found.text


def test_something_that_fills_up_is_seen_before_it_is_full():
    found = judge("disk", _course(60, spread=0.0005, change=lambda age, v: v + (7200 - age) / 7200 * 4 if age <= 7200 else v), NOW)
    assert found.method == "steady growth" and "95%" in found.text and "hours" in found.text
    assert judge("disk", _course(60, spread=0.0005, change=lambda age, v: v + (7200 - age) / 7200 * 0.5 if age <= 7200 else v), NOW) is None, "so slow a growth takes days"


def test_an_unknown_measure_is_watched_by_its_own_range():
    assert "Queue depth went up" in judge("queue-depth", _course(20, change=lambda age, v: 400 if age <= 300 else v), NOW).text


def test_traffic_that_stops_is_noticed_though_it_swings_all_day():
    busy = [(t, 3e6 * (1 + 0.5 * ((t // 1200) % 2))) for t, _ in _course(1)]
    assert judge("net-in", busy, NOW) is None
    assert judge("net-in", [(t, 0 if t > NOW - 300 else v) for t, v in busy], NOW).method == "usual range"


def test_in_the_first_days_only_what_comes_suddenly_counts():
    morning = _course(10, change=lambda age, v: v + 45 * max(0, 1 - age / 7200))
    assert judge("cpu", morning, NOW) is None
    assert judge("cpu", morning, NOW, [(8, 14), (9, 15), (7, 16)]) is not None, "but not like this on any earlier day"


def test_a_fault_that_lasts_does_not_become_usual_while_its_signal_is_open():
    since = NOW - 5 * HOUR
    long = _course(12, hours=11, change=lambda age, v: v * 6 if age <= 5 * HOUR else v)
    assert judge("cpu", [p for p in long if p[0] > NOW - 6 * HOUR], NOW) is None
    assert judge("cpu", long, NOW, opened=since + 180).method == "usual range"


def test_measures_that_move_together_are_named_and_the_others_are_not():
    def wave(age, v):
        return v * (4 if (age // 300) % 2 else 1) if age <= 1800 else v
    series = dict(cpu=_course(12, change=wave, seed=1), load=_course(1, change=wave, seed=2), mem=_course(50, seed=3))
    assert watching.moved_with("cpu", series, NOW) == ["load"]


# keeping ----------------------------------------------------------------------------------------------------------------------------------
def test_readings_are_summed_up_by_the_hour_and_old_ones_let_go(tmp_path):
    kept, hour = Readings(tmp_path / "readings.db"), int(NOW // HOUR)
    kept.add(1, [("cpu", (hour - 1) * HOUR + i * 60, float(i)) for i in range(60)])
    kept.add(1, [("cpu", NOW - RAW_SECONDS - 100, 5.0), ("cpu", float("nan"), 1.0)])
    kept.tidy(NOW)
    assert all(kept.same_hour(1, "cpu", ((hour - 1) + 24 * d + near) * HOUR) == [(3.0, 56.0)] for d in (1, 2) for near in (-1, 0, 1)) and kept.same_hour(1, "cpu", (hour + 21) * HOUR) == []
    assert kept.same_hour(1, "cpu", NOW) == [], "today is no earlier day"
    assert len(kept.since(1, 0, NOW)["cpu"]) == 60


def test_a_server_has_only_so_many_measures(tmp_path):
    kept = Readings(tmp_path / "readings.db")
    assert kept.add(1, [(f"m{i}", NOW, 1.0) for i in range(60)]) == 40
    assert kept.add(1, [("m1", NOW + 1, 1.0), ("m59", NOW + 1, 1.0)]) == 1


def test_a_thinned_course_keeps_its_spike():
    points = [(float(i), 1.0) for i in range(5000)]
    points[4321] = (4321.0, 50.0)
    short = thinned(points, 240)
    assert len(short) <= 240 and (4321.0, 50.0) in short


# collecting -------------------------------------------------------------------------------------------------------------------------------
def test_a_collector_signs_in_with_its_own_key_and_nothing_else(office):
    ada, now = office("ada"), time.time()
    one, key = _add(ada, "web-1")
    two, other = _add(ada, "db-1")
    assert _send(office.nobody, key, ("cpu", now, 12.5)).json() == dict(taken=1, refused=0, why=None)
    listed = {a["name"]: a for a in ada.get("/api/assets").json()}
    assert listed["web-1"]["state"] == "live" and listed["web-1"]["latest"][0]["value"] == 12.5 and listed["db-1"]["state"] == "never"
    assert _send(office.nobody, "sck_wrong", ("cpu", now, 1)).status_code == 401 and ada.post("/api/collect", json=dict(readings=[])).status_code == 401, "a signed-in person is no collector"
    fresh = ada.post(f"/api/assets/{one}/key").json()["key"]
    assert _send(office.nobody, key, ("cpu", now, 1)).status_code == 401 and _send(office.nobody, fresh, ("cpu", now, 1)).status_code == 200
    assert not any(key.encode() in f.read_bytes() for f in office.app.state.db.file.parent.glob("secant.db*")), "only the hash is kept"
    assert ada.delete(f"/api/assets/{two}").status_code == 204 and _send(office.nobody, other, ("cpu", now, 1)).status_code == 401
    assert [a["name"] for a in ada.get("/api/assets").json()] == ["web-1"] and ada.post("/api/assets", json=dict(name="DB-1")).status_code == 409


def test_impossible_readings_are_refused_and_said(office):
    _, key = _add(office("ada"), "web-1")
    now = time.time()
    answer = _send(office.nobody, key, ("cpu", now, 1), ("cpu", now - 7 * HOUR, 1), ("cpu", now + HOUR, 1)).json()
    assert (answer["taken"], answer["refused"]) == (1, 2) and "clocks" in answer["why"]
    for bad in (dict(measure="CPU; DROP", at=now, value=1), dict(measure="cpu", at="soon", value=1), dict(measure="cpu", at=now, value=1, host="x")):
        assert office.nobody.post("/api/collect", headers=dict(Authorization=f"Bearer {key}"), json=dict(readings=[bad])).status_code == 422
    assert office.nobody.post("/api/collect", headers=dict(Authorization=f"Bearer {key}"), content='{"readings":[{"measure":"cpu","at":%f,"value":NaN}]}' % now).status_code in (200, 422)
    assert all(v["value"] == v["value"] for v in office("vera").get("/api/assets").json()[0]["latest"])


def test_a_collector_that_calls_all_the_time_is_slowed_down(office, monkeypatch):
    monkeypatch.setattr(assets, "CALLS_A_MINUTE", 3)
    _, key = _add(office("ada"), "web-1")
    assert [_send(office.nobody, key).status_code for _ in range(4)] == [200, 200, 200, 429]


@pytest.mark.parametrize("name", ["", "two words", "../x", "a\"} 1", "-x", "x" * 61])
def test_a_server_name_is_safe_to_write_into_a_file(office, name):
    assert office("ada").post("/api/assets", json=dict(name=name)).status_code == 422


# signals ----------------------------------------------------------------------------------------------------------------------------------
def _fill(office, asset: int, now: float, **courses) -> None:
    office.app.state.readings.add(asset, [(m.replace("_", "-"), t, v) for m, points in courses.items() for t, v in points])


def test_a_signal_opens_once_stays_open_and_closes_when_it_is_over(office):
    ada, watch, now = office("ada"), office.app.state.watch, time.time()
    asset, _ = _add(ada, "web-1")
    _fill(office, asset, now, cpu=_course(12, now, change=lambda age, v: v * 6 if age <= 300 else v))
    watch.clock = lambda: now
    watch.look()
    watch.look()
    signals = ada.get("/api/signals").json()
    assert len(signals) == 1 and signals[0]["method"] == "usual range" and signals[0]["words"] == "Processor in use" and signals[0]["closed_at"] is None
    assert ada.get("/api/assets").json()[0]["open_signals"] == 1
    later = now + 900
    _fill(office, asset, later, cpu=[(now + i * 10, 12.0) for i in range(1, 91)])
    watch.clock = lambda: later
    watch.look()
    assert ada.get("/api/signals").json()[0]["closed_at"] and ada.get("/api/signals", params=dict(open=True)).json() == []


def test_a_server_that_falls_silent_is_a_signal_but_not_right_after_secant_started(office):
    ada, watch, now = office("ada"), office.app.state.watch, time.time()
    asset, _ = _add(ada, "web-1")
    _fill(office, asset, now, cpu=_course(12, now - 600, hours=1))
    watch.clock = lambda: now
    watch.look()
    assert ada.get("/api/signals").json() == []
    watch.clock = lambda: now + 130
    watch.look()
    s = ada.get("/api/signals").json()[0]
    assert s["method"] == "silence" and s["severity"] == "HIGH" and ada.get("/api/assets").json()[0]["state"] == "silent"
    watch.clock = lambda: now + 9 * HOUR
    watch.look()
    assert ada.get("/api/signals").json()[0]["closed_at"] is None, "it is as silent as before"
    _fill(office, asset, now, cpu=[(now + 9 * HOUR + 5, 12.0)])
    watch.clock = lambda: now + 9 * HOUR + 10
    watch.look()
    assert ada.get("/api/signals").json()[0]["closed_at"]


def test_a_signal_is_investigated_and_leads_to_the_server_that_caused_it(office):
    ada, ida, watch, now = office("ada"), office("ida"), office.app.state.watch, time.time()
    web, db = _add(ada, "web-1")[0], _add(ada, "db-1")[0]
    assert ada.put(f"/api/assets/{web}/uses", json=dict(uses=[db])).json()["uses"] == [db]
    for seed, (asset, factor) in enumerate(((web, 1), (db, 6))):
        _fill(office, asset, now, cpu=_course(12, now, seed=seed, change=lambda age, v, f=factor: v * f if age <= 900 else v), mem=_course(48, now, seed=seed + 9),
              latency=_course(4, now, seed=seed + 5, change=lambda age, v, f=factor: v * f * 3 if age <= 900 and f > 1 else v))
    watch.clock = lambda: now - 700
    watch.look()
    watch.clock = lambda: now
    signal = next(s for s in ida.get("/api/signals").json() if s["asset"] == "db-1")
    assert office("vera").post(f"/api/signals/{signal['id']}/investigate").status_code == 403
    run = ida.post(f"/api/signals/{signal['id']}/investigate").json()
    for _ in range(600):
        run = ida.get(f"/api/runs/{run['id']}").json()
        if run["state"] not in ("queued", "running"):
            break
        time.sleep(0.05)
    assert run["state"] == "incident", run["message"]
    incident = ida.get(f"/api/incidents/{run['incident_id']}").json()
    assert incident["root"] == "service:db-1" and incident["verdict"] == "LIKELY_CAUSE" and incident["band"] != "HIGH", "readings alone never prove a cause"
    linked = next(s for s in ida.get("/api/signals").json() if s["id"] == signal["id"])
    assert (linked["run_id"], linked["incident_id"]) == (run["id"], run["incident_id"])
    found = ida.get(f"/api/runs/{run['id']}/breakdown").json()
    assert {"web-1", "db-1"} <= {p["id"] for p in found["parts"]} and any(r["part"] == "db-1" for r in found["readings"])


def test_too_short_a_history_is_not_investigated(office):
    ada, watch, now = office("ada"), office.app.state.watch, time.time()
    asset, _ = _add(ada, "web-1")
    _fill(office, asset, now, disk=_course(97, now, hours=0.2, spread=0.0001))
    watch.clock = lambda: now
    watch.look()
    answer = ada.post(f"/api/signals/{ada.get('/api/signals').json()[0]['id']}/investigate")
    assert answer.status_code == 409 and "40 minutes" in answer.json()["error"] and ada.post("/api/signals/99/investigate").status_code == 404


def test_courses_are_thinned_and_links_only_go_to_watched_servers(office):
    ada, now = office("ada"), time.time()
    asset, _ = _add(ada, "web-1")
    _fill(office, asset, now, cpu=_course(12, now))
    seen = ada.get(f"/api/assets/{asset}/readings", params=dict(hours=6)).json()["courses"][0]
    assert seen["words"] == "Processor in use" and len(seen["points"]) <= assets.POINTS and seen["usual"] == pytest.approx(12, abs=1)
    assert ada.get(f"/api/assets/{asset}/readings", params=dict(hours=999)).status_code == 422
    assert ada.put(f"/api/assets/{asset}/uses", json=dict(uses=[asset])).status_code == 422 and ada.put(f"/api/assets/{asset}/uses", json=dict(uses=[77])).status_code == 422


def test_the_watch_goes_on_after_an_error(office, monkeypatch):
    watch, looks = office.app.state.watch, []

    def broken():
        looks.append(1)
        raise sqlite3.OperationalError("disk I/O error")
    monkeypatch.setattr(watch, "look", broken)
    watch.start(0.01)
    time.sleep(0.2)
    watch.stop()
    assert len(looks) > 2


# the database step ------------------------------------------------------------------------------------------------------------------------
def test_a_used_database_is_copied_before_its_shape_changes_and_keeps_its_rows(tmp_path):
    file = tmp_path / "secant.db"
    con = sqlite3.connect(file, isolation_level=None)
    con.executescript((MIGRATIONS / "001_start.sql").read_text(encoding="utf-8") + "\nPRAGMA user_version = 1;")
    con.execute("INSERT INTO users (name, password, role, created_at) VALUES ('ada', 'x', 'admin', '2026-12-01')")
    shape = dict(con.execute("SELECT name, sql FROM sqlite_master WHERE sql IS NOT NULL").fetchall())
    con.close()
    db = Database(file)
    copy = sqlite3.connect(tmp_path / "secant-before-002.db")
    assert copy.execute("PRAGMA user_version").fetchone()[0] == 1 and copy.execute("SELECT name FROM users").fetchall() == [("ada",)]
    with db.read() as con:
        after = {r["name"]: r["sql"] for r in con.execute("SELECT name, sql FROM sqlite_master WHERE sql IS NOT NULL")}
        assert con.execute("SELECT name FROM users").fetchone()[0] == "ada" and shape.items() <= after.items(), "no table that was there is changed"
    assert not list(tmp_path.glob("*.part"))
    Database(tmp_path / "new" / "secant.db")
    assert not list((tmp_path / "new").glob("*before*")), "a new database has nothing to copy"


def test_without_a_good_copy_nothing_changes(tmp_path, monkeypatch):
    file = tmp_path / "secant.db"
    con = sqlite3.connect(file, isolation_level=None)
    con.executescript((MIGRATIONS / "001_start.sql").read_text(encoding="utf-8") + "\nPRAGMA user_version = 1;")
    con.close()
    monkeypatch.setattr(Database, "_copy", lambda self, step: (_ for _ in ()).throw(RuntimeError("no room")))
    with pytest.raises(RuntimeError):
        Database(file)
    assert sqlite3.connect(file).execute("PRAGMA user_version").fetchone()[0] == 1


# the collector ----------------------------------------------------------------------------------------------------------------------------
def test_the_collector_reads_this_computer(capsys):
    if sys.platform not in ("linux", "win32"):
        pytest.skip("it knows Linux and Windows")
    assert secant_collector.main(["--show"]) == 0
    seen = json.loads(capsys.readouterr().out)
    assert {"cpu", "mem", "disk"} <= set(seen) and all(0 <= seen[m] <= 100 for m in ("cpu", "mem", "disk"))


@pytest.mark.parametrize("url, key", [("", "sck_x"), ("http://localhost:1", ""), ("http://secant.example", "sck_x"), ("ftp://localhost", "sck_x")])
def test_the_collector_starts_only_with_a_key_and_a_safe_address(monkeypatch, url, key):
    monkeypatch.setenv("SECANT_URL", url)
    monkeypatch.setenv("SECANT_COLLECTOR_KEY", key)
    assert secant_collector.main(["--times", "1"]) == 2


def test_a_counter_that_starts_again_gives_no_rate(monkeypatch):
    steps = iter([{"cpu.all": 100.0, "cpu.idle": 50.0, "net-in": 900.0}, {"cpu.all": 200.0, "cpu.idle": 125.0, "net-in": 10.0}])
    monkeypatch.setattr(secant_collector, "linux_counters", lambda: next(steps))
    monkeypatch.setattr(secant_collector, "windows_counters", lambda: next(steps))
    monkeypatch.setattr(secant_collector, "linux_levels", dict)
    monkeypatch.setattr(secant_collector, "windows_levels", dict)
    assert secant_collector.Collector().read() == dict(cpu=25.0)


def test_the_collector_sends_to_a_running_service_and_catches_up_after_a_break(office, monkeypatch):
    """A real service on a real port, a real collector process, and in between a time when nobody answers."""
    ada = office("ada")
    asset, key = _add(ada, "this-computer")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = dict(SECANT_URL=f"http://127.0.0.1:{port}", SECANT_COLLECTOR_KEY=key, PATH="", SYSTEMROOT=__import__("os").environ.get("SYSTEMROOT", ""))
    code = "import sys; sys.path.insert(0, sys.argv.pop(1)); import secant_collector as c, time; real = time.sleep; c.time.sleep = lambda s: real(0.5); sys.exit(c.main(sys.argv[1:]))"
    collector = subprocess.Popen([sys.executable, "-c", code, str(ROOT / "collector"), "--times", "8"], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(1.6)
    server = uvicorn.Server(uvicorn.Config(office.app, host="127.0.0.1", port=port, log_level="critical", lifespan="off"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    said, wrong = collector.communicate(timeout=30)
    server.should_exit = True
    thread.join(10)
    assert collector.returncode == 0 and "takes the readings" in said and "kept and sent later" in wrong, (said, wrong)
    kept = office.app.state.readings.since(asset, 0, time.time())
    assert len(kept["mem"]) == 8, "the readings from before the service answered are there too"


def test_nothing_about_the_computer_but_numbers_is_sent(monkeypatch):
    sent = []
    monkeypatch.setattr(secant_collector.urllib.request, "urlopen", lambda ask, timeout: sent.append(ask) or io.BytesIO(b'{"taken": 1, "refused": 0, "why": null}'))
    secant_collector.send("http://localhost:1/", "sck_x", [("cpu", NOW, 1.0)])
    assert json.loads(sent[0].data) == dict(readings=[dict(measure="cpu", at=NOW, value=1.0)]) and sent[0].full_url == "http://localhost:1/api/collect"
    assert app_module.LARGEST_BODY > len(json.dumps(dict(readings=[dict(measure="latency-errors", at=NOW + 0.1234567, value=123456789.1234)] * secant_collector.AT_ONCE)))


# how well it notices ----------------------------------------------------------------------------------------------------------------------
def test_the_measurement_can_be_repeated_and_the_page_shows_what_was_measured():
    job = (5, 0, "A process takes the whole processor", "secant")
    assert measured._faulty(job) == measured._faulty(job) and measured._faulty(job)[2] < 10
    page = measured.PAGE.read_text(encoding="utf-8")
    assert measured.filled(page, json.loads(measured.RESULT.read_text(encoding="utf-8"))) == page, "run: python -m bench.signals --write"
