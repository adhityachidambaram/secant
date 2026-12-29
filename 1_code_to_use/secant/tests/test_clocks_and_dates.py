"""Auditor A8: dates that can be read two ways, and clocks named by their letters."""
import pytest

from ingest.anything.sources import open_all
from ingest.anything.times import STAMP, moment, one_way_round


@pytest.mark.parametrize("said,utc", [("2026-12-21 10:00:00 IST", "04:30"), ("2026-12-21 10:00:00 PST", "18:00"), ("2026-12-21 10:00:00+05", "05:00"), ("2026-12-21 10:00:00+05:30", "04:30"),
                                      ("Dec 21 10:00:00 IST 2026", "04:30"), ("Dec 21 10:00:00 UTC 2026", "10:00"), ("2026/12/21 10:00:00 CET", "09:00"), ("2026-12-21 10:00:00 UTC", "10:00"), ("2026-12-21T10:00:00Z", "10:00")])
def test_a_clock_is_read_the_same_in_a_field_and_in_a_line(said, utc):
    assert moment(said) == f"2026-12-21T{utc}:00" and moment(STAMP.search(f"[x] {said} ERROR orders: disk full").group(0)) == f"2026-12-21T{utc}:00"


@pytest.mark.parametrize("line", ["2026-12-21 10:00:00 ESTIMATE is late", "2026-12-21 10:00:00 -12 items left", "2026-12-21 10:00:00-1 of 3"])
def test_words_and_numbers_after_a_time_are_no_clock(line):
    assert STAMP.search(line).group(0) == "2026-12-21 10:00:00"


def test_one_late_date_tells_how_the_whole_file_writes_them():
    assert one_way_round("03/04/2026,1\n13/04/2026,2") == ("2026-04-03,1\n2026-04-13,2", None)
    assert one_way_round("03/04/2026,1\n04/13/2026,2") == ("2026-03-04,1\n2026-04-13,2", None)
    assert one_way_round("03/04/2026 08:15:00") [0] == "03/04/2026 08:15:00" and "read as March 4" in one_way_round("03/04/2026")[1]
    assert one_way_round("13/04/2026 04/13/2026") == ("13/04/2026 04/13/2026", "dates of both kinds, day first and month first")


def test_dates_that_need_no_word():
    for text in ("no dates", "2026-12-21", "05/05/2026", "https://x.example/12/25/2026/page", "3.4.2026"):
        assert one_way_round(text) == (text, None)


def test_the_doubt_is_written_down_and_a_table_is_read_one_way(tmp_path):
    (tmp_path / "ledger.csv").write_text("day,amount\n03/04/2026,5\n04/04/2026,6\n13/04/2026,7\n")
    (tmp_path / "runs.csv").write_text("job,day,status\norders,03/04/2026,failed\n")
    found = open_all(tmp_path)
    assert [r["day"] for r in found.tables["ledger"]] == ["2026-04-03", "2026-04-04", "2026-04-13"]
    assert [a for a in found.assumed if a.startswith("runs.csv")] and not [a for a in found.assumed if a.startswith("ledger.csv")]
