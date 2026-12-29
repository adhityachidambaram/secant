"""Auditor S1 to S4: a small file can stand for very much, and thousands of alike files must not push out the few that matter."""
import gzip
import io
import json
import zipfile
from pathlib import Path

import pytest

from ingest.anything import sources, stream
from ingest.anything.sources import open_all

LINE = b"2026-12-21T03:00:00 INFO orders: fine and well\n"


def test_yaml_that_names_itself_over_and_over_is_set_aside(tmp_path):
    rows = ["a: &a {k1: x, k2: x, k3: x}"] + [f"{c}: &{c} {{{', '.join(f'm{i}: *{p}' for i in range(9))}}}" for p, c in zip("abcdefgh", "bcdefghi")]
    (tmp_path / "settings.yaml").write_text("\n".join(rows))
    (tmp_path / "changes.yaml").write_text("- {id: c1, time: 2026-12-20T10:00:00, message: Change the price list}\n")
    found = open_all(tmp_path)
    assert any("settings.yaml" in x and "more than a million values" in x for x in found.not_read)
    assert [r.value["id"] for r in found.records] == ["c1"]


def test_ordinary_names_in_yaml_are_read(tmp_path):
    (tmp_path / "changes.yaml").write_text("base: &b {author: x}\nchanges:\n  - {id: c1, time: 2026-12-20T10:00:00, message: One, meta: *b}\n  - {id: c2, time: 2026-12-20T11:00:00, message: Two, meta: *b}\n")
    assert {r.value.get("id") for r in open_all(tmp_path).records} >= {"c1", "c2"}


def test_the_few_files_of_a_kind_are_read_before_the_thousandth_log(tmp_path, monkeypatch):
    monkeypatch.setattr(sources, "MOST_FILES", 20)
    (tmp_path / "logs").mkdir()
    for i in range(60):
        (tmp_path / "logs" / f"n{i}.log").write_text(f"2026-12-21T03:00:00 INFO orders: file {i}\n")
    (tmp_path / "runs.csv").write_text("job,day,status\norders,2026-12-21,failed\n")
    (tmp_path / "z.sql").write_text("SELECT day, SUM(amount) AS total FROM orders GROUP BY day")
    found = open_all(tmp_path)
    assert found.tables and found.queries and len(found.texts) == 18
    assert any("42 of 62 files" in x and "42 of logs/*.log" in x for x in found.not_read)


def zipped(*members):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in members:
            z.writestr(name, data)
    return out.getvalue()


def test_archives_together_may_not_unpack_to_more_than_one_may(tmp_path, monkeypatch):
    monkeypatch.setattr(sources, "MOST_UNPACKED", 100_000)
    inner = [zipped((f"day{i}.log", LINE.replace(b"fine", b"fine%d" % i) * 800)) for i in range(5)]
    (tmp_path / "all.zip").write_bytes(zipped(*((f"p{i}.zip", x) for i, x in enumerate(inner))))
    found = open_all(tmp_path)
    assert 1 <= len(found.texts) < 5 and any("with the archives before it" in x for x in found.not_read)


def test_a_member_too_large_to_hold_is_thinned_and_one_document_is_set_aside(tmp_path, monkeypatch):
    monkeypatch.setattr(sources, "LARGEST", 100_000)
    (tmp_path / "a.zip").write_bytes(zipped(("big.log", LINE * 3_000 + b"2026-12-21T03:00:09 ERROR orders: disk full\n"), ("rows.json", json.dumps([dict(a=1, b=[1, 2])] * 9_000))))
    found = open_all(tmp_path)
    assert "disk full" in " ".join(t for t, _ in found.texts)
    assert any("rows.json" in x and "one record a line" in x for x in found.not_read) and any("big.log" in x and "too large to hold" in x for x in found.not_read)


@pytest.mark.parametrize("times,stopped", [(1, False), (100, True)])
def test_a_packed_file_is_not_unpacked_without_end(tmp_path, monkeypatch, times, stopped):
    monkeypatch.setattr(stream, "_most_of", lambda file: 500_000)
    file = Path(tmp_path / "x.log.gz")
    file.write_bytes(gzip.compress(LINE * 1_000 * times))
    _, what = stream.read_large(file)
    assert ("stopped_after_bytes" in what) is stopped and what["lines_read"] <= 1_000 * times and what["bytes_read"] < 600_000


def test_how_much_of_a_packed_file_is_read(tmp_path):
    (tmp_path / "x.gz").write_bytes(gzip.compress(LINE))
    (tmp_path / "x.log").write_bytes(LINE)
    assert stream._most_of(tmp_path / "x.gz") == 200_000_000 and stream._most_of(tmp_path / "x.log") == float("inf")
