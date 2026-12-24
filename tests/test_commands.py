"""A person who mistypes something gets one line that says what is wrong, never a Python traceback."""
from __future__ import annotations

import importlib
import json
from pathlib import Path

import pytest

import demo
from agent import decide, review
from agent.__main__ import main as investigate
from bench.suite import main as suite
from harness import replay
from ingest.__main__ import main as ingest
from service.__main__ import main as service

ROOT = Path(__file__).resolve().parent.parent
TRACE = ROOT / "outputs" / "sample_01_upstream_schema" / "reasoning_trace.json"
SAMPLE = ROOT / "bundles" / "sample_02_false_alarm.json"


@pytest.fixture
def files(tmp_path, monkeypatch) -> Path:
    monkeypatch.setenv("SECANT_DATA", str(tmp_path / "data"))
    for name, text in dict(broken="{ not json", other='{"a": 1}', empty="").items():
        (tmp_path / f"{name}.json").write_text(text, encoding="utf-8")
    (tmp_path / "nothing").mkdir()
    trace = json.loads(TRACE.read_text(encoding="utf-8"))
    trace["steps"][1]["notes"] = "edited"
    (tmp_path / "edited.json").write_text(json.dumps(trace), encoding="utf-8")
    (tmp_path / "secant.yaml").write_text("name: x\n", encoding="utf-8")
    (tmp_path / "broken.yaml").write_text("name: [\n", encoding="utf-8")
    return tmp_path


def _decide(file: str) -> list[str]:
    return ["--package", file, "--decision", "approve", "--reviewer", "A", "--reason", "B", "--plan-hash", "0"]


@pytest.mark.parametrize("command, arguments, says", [
    (investigate, ["--bundle", "{f}/nowhere.json", "--out", "{f}/o"], "does not exist"),
    (investigate, ["--bundle", "{f}/broken.json", "--out", "{f}/o"], "not valid JSON"),
    (investigate, ["--bundle", "{f}/other.json", "--out", "{f}/o"], "no alert, run, log line or change with a time"),
    (investigate, ["--bundle", "{f}/nothing", "--out", "{f}/o"], "no alert, run, log line or change with a time"),
    (ingest, ["check", "--project", "{f}/nowhere"], "does not exist"),
    (ingest, ["check", "--project", "{f}/secant.yaml"], "warehouse: Field required"),
    (ingest, ["check", "--project", "{f}/broken.yaml"], "not valid YAML"),
    (replay.main, ["--trace", "{f}/nowhere.json"], "No such file"),
    (replay.main, ["--trace", "{f}/broken.json"], "not valid JSON"),
    (replay.main, ["--trace", "{f}/other.json"], "is not a trace"),
    (replay.main, ["--trace", "{f}/edited.json"], "does not match its recorded hash"),
    (decide.main, _decide("{f}/nowhere.json"), "No such file"),
    (decide.main, _decide("{f}/other.json"), "not a package that Secant wrote"),
    (service, ["add-project", "{f}/nowhere"], "does not exist"),
    (service, ["add-user", " ", "--role", "admin"], "needs a name"),
])
def test_wrong_input_is_answered_in_one_line(files, capsys, command, arguments, says):
    assert command([a.replace("{f}", files.as_posix()) for a in arguments]) == 2
    lines = capsys.readouterr().err.strip().splitlines()
    assert len(lines) == 1 and says in lines[0], lines
    assert not (files / "o").exists(), "nothing is written for an incident that was not read"


@pytest.mark.parametrize("command, arguments, says", [
    (review.main, ["--package", "{f}/nowhere.json"], "no package at"),
    (review.main, ["--package", "{f}/other.json"], "not a package that Secant wrote"),
    (suite, ["score", "--incidents", "{f}/nowhere", "--out", "{f}/s.json"], "no incidents in"),
])
def test_a_wrong_path_ends_with_the_usage(files, capsys, command, arguments, says):
    with pytest.raises(SystemExit) as stopped:
        command([a.replace("{f}", files.as_posix()) for a in arguments])
    assert stopped.value.code == 2 and says in capsys.readouterr().err


@pytest.mark.parametrize("name, value", [("SECANT_WATCH_SECONDS", "abc"), ("SECANT_WORKERS", "99"), ("SECANT_SESSION_HOURS", "-1"), ("SECANT_LEVEL", "9")])
def test_a_wrong_setting_is_named_before_anything_starts(files, capsys, monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    assert service(["check-audit"]) == 2
    assert name in capsys.readouterr().err
    assert not (files / "data").exists()


def test_the_demo_says_which_python_to_use(monkeypatch):
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)
    with pytest.raises(SystemExit, match="use the Python in .venv"):
        importlib.reload(demo)


def test_a_wrong_level_stops_an_investigation(files, capsys, monkeypatch):
    monkeypatch.setenv("SECANT_LEVEL", "3")
    assert investigate(["--bundle", str(SAMPLE), "--out", str(files / "o")]) == 2
    assert "SECANT_LEVEL is 1 or 2" in capsys.readouterr().err
