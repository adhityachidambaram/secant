"""Gap 5: the dependency map marks each link by how sure it is, and a link is never a cause by itself."""
import json
from pathlib import Path



def _case(tmp: Path, spans: bool) -> Path:
    d = tmp / "case"
    d.mkdir()
    logs = []
    for i in range(40):
        logs.append(dict(ts=f"2026-12-28T10:{i // 2:02d}:{(i % 2) * 30:02d}Z", node="checkout", level="ERROR" if i >= 20 else "INFO",
                         msg="payment call failed: timeout talking to payments" if i >= 20 else "calling payments for order 12"))
    (d / "logs.jsonl").write_text("".join(json.dumps(x) + "\n" for x in logs))
    (d / "alert.json").write_text(json.dumps(dict(id="a1", kind="service", node="checkout", service="checkout", day="2026-12-28", fired_at="2026-12-28T10:12:00Z", summary="checkout errors")))
    return d


def test_lines_that_name_a_callee_give_a_probable_link(tmp_path):
    from secant_court.bundle import Bundle
    from secant_court.deps import dependency_map
    d = _case(tmp_path, spans=False)
    with Bundle(d) as b:
        found = dependency_map(b, 1798445000)
    links = {(x["caller"], x["callee"]): x["level"] for x in found["links"]}
    assert links.get(("checkout", "payments")) in ("probable", "suspected")
    assert "never by itself a cause" in found["note"]


def test_a_service_that_writes_nothing_is_found_from_its_callers_lines(tmp_path):
    from secant_court.bundle import Bundle
    from secant_court.deps import dependency_map
    d = _case(tmp_path, spans=False)
    with Bundle(d) as b:
        found = dependency_map(b, 1798445000)
    assert "payments" in found["unseen"]
