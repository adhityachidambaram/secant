"""Auditor B1: edits side by side, or of the same words, in one query. Each one that did harm is named, and none is cleared because it came out with another."""
from secant_court.edits import stuck_under, take_out, undo_edit

BASE = "SELECT day, SUM(amount) AS total\nFROM sales\nWHERE state = 'paid'\nGROUP BY day"


def edit(id, before, old, new):
    return dict(id=id, before=before, after=before.replace(old, new, 1))


def test_a_line_added_at_the_same_spot_comes_out_alone():
    one = edit("a", BASE, "state = 'paid'", "state = 'paid'\n  AND shop <> 'x'")
    two = edit("b", one["after"], "state = 'paid'", "state = 'paid'\n  AND shop <> 'y'")
    assert undo_edit(two["after"], one["before"], one["after"]) == BASE.replace("'paid'", "'paid'\n  AND shop <> 'y'")


def test_added_words_that_stand_there_twice_are_not_guessed_at():
    one = edit("a", BASE, "state = 'paid'", "state = 'paid' AND shop <> 'x'")
    now = one["after"].replace("state = 'paid'", "(state = 'open' AND shop <> 'x' OR state = 'paid')")
    assert undo_edit(now, one["before"], one["after"]) in (None, now.replace("'paid') AND shop <> 'x'", "'paid')"))


def test_a_value_rewritten_twice_comes_out_together_and_a_third_edit_stays():
    one = edit("a", BASE, "SUM(amount)", "SUM(amount * 0.6)")
    two = edit("b", one["after"], "0.6", "0.42")
    three = edit("c", two["after"], "FROM sales", "FROM sales -- all shops")
    chain, now = [one, two, three], three["after"]
    assert undo_edit(now, one["before"], one["after"]) is None
    assert [e["id"] for e in stuck_under(now, chain, one)] == ["b"]
    assert take_out(now, [one, two]) == BASE.replace("FROM sales", "FROM sales -- all shops")
