"""Services that were stopped, killed or started, read from their own lines and from those of the machine that runs them."""
from __future__ import annotations

import pytest

from secant_court.said import listen, shape
from secant_court.stops import about, own
from secant_court.telemetry import rank

SINCE = 600


def _steady(service: str = "shop") -> list[tuple]:
    return [(float(t), service, "INFO", "GET /cart 200", 1) for t in range(0, 900, 5)]


@pytest.mark.parametrize("text, expected", [
    ("2030-01-02 container died 9f3c (image=registry/till:3, name=till, health_status=healthy)", ("till", True)),
    ("container start 9f3c (image=registry/till:3, name=till)", ("till", False)),
    ("Stopping price-list container...", ("price-list", True)),
    ("Started price-list.service - Prices.", ("price-list", False)),
    ("till.service: Main process exited, code=killed, status=9/KILL", ("till", True)),
    (" notice: Actions: Stop       till-bundle-podman-0      (  host-1 )  due to node availability", ("till-bundle", True)),
    ("backend till_be has no server available!", ("till", True)),
    ("Back-off restarting failed container till in pod till-5d", ("till", True)),
    ("container health_status 9f3c (image=registry/till:3, name=till, health_status=healthy)", None),
    ("Actions: Stop ip-10.0.0.7 ( host-1 )", None),
    ("Stopped 0a1b2c3d4e5f6a7b8c9d-77aa.service", None),
    ("Started libcrun container.", None),
    ("Starting system activity accounting tool...", None)])
def test_what_a_machine_writes_about_a_service(text, expected):
    assert about(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("Caught SIGTERM, stopping children", True), ("npm ERR! signal SIGTERM", True), ("Child 114 exited with status 0", True), ("WSGI server has stopped.", True),
    ("Starting 5 workers", False), ("Started TillApplication in 12.3 seconds (JVM running for 13.1)", False), ("listening on 0.0.0.0:8080", False),
    ("order 17 started its journey", None), ("GET /cart 200", None)])
def test_what_a_service_says_about_itself(text, expected):
    assert own(text) is expected


def test_a_stopped_service_is_named_from_the_lines_of_its_machine():
    lines = _steady() + [(601.0, "", "", "Stopping till container...", 1), (602.0, "", "", "container died 9f3c (image=x, name=till)", 1)]
    said = listen(lines, SINCE, {"shop"})
    assert said["till"].down == 2 and said["till"].changed == 601
    assert rank(None, SINCE, said)[0].node == "till"


def test_one_service_under_two_spellings_is_one():
    lines = _steady() + _steady("price-list") + [(601.0, "", "", "container died 9f3c (image=x, name=price_list)", 1)]
    said = listen(lines, SINCE, {"shop", "price-list"})
    assert said["price-list"].down == 1 and "price_list" not in said


def test_a_restart_long_after_the_start_is_a_consequence():
    lines = _steady() + [(880.0, "", "", "container died 9f3c (image=x, name=till)", 1)]
    assert "till" not in listen(lines, SINCE, {"shop"})


def test_every_pattern_passes_the_quick_filter():
    for text in ("npm ERR! signal SIGTERM", "process 7 died", "signal SIGINT", "signal SIGKILL", "signal SIGQUIT", "server till/a1 is DOWN", "container oom 9f3c (name=till)", "container till failed startup probe"):
        assert own(text) or about(text), text


def test_numbers_of_any_form_make_no_new_kind_of_line():
    assert shape("order 17 took 3.25 s from 10.0.0.7:8080") == shape("order 9 took 12 s from 10.0.0.12:443") != shape("order 9 failed")


def test_what_stops_and_starts_all_the_time_is_no_news():
    lines = _steady() + [(float(t), "", "", "container died 9f3c (image=x, name=nightly)", 1) for t in range(10, 900, 60)]
    assert "nightly" not in listen(lines, SINCE, {"shop"})
