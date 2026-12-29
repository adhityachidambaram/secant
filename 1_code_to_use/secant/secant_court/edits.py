"""Take one edit out of a query and leave every other edit in place, the way a reverse patch does.

Several people may have changed the same query since the last healthy day. Putting back an old version would also undo their work,
so the undone query is built from the query that runs now. When two edits touched the same words there is no such query, and the
answer is None."""
from __future__ import annotations

import re
from difflib import SequenceMatcher

_PIECE = re.compile(r"\s+|\w+|[^\w\s]")


def undo_edit(current: str, before: str, after: str) -> str | None:
    """The current text without one earlier edit. Checked by redoing the edit, which must give the current text back.
    Whole lines are tried first, as a merge tool does: placed word by word, a restored line can land in the middle of a neighbour's edit."""
    if current == after:
        return before
    for by_line in (True, False):
        undone = _transplant(current, after, before, by_line)
        if undone is not None and _transplant(undone, before, after, by_line) == current:
            return undone
    return _without_what_it_added(current, before, after)


def _without_what_it_added(current: str, before: str, after: str) -> str | None:
    """An edit that only added words is taken out by deleting them, when each run of added words stands exactly once in the query that runs now.
    Two edits that each add a line at the same spot leave no doubt about what to delete, only about where a line would go back."""
    for by_line in (True, False):
        a, b, out = (t.split("\n") if by_line else _PIECE.findall(t) for t in (before, after, current))
        steps = [s for s in SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if s[0] != "equal"]
        if not steps or any(kind != "insert" for kind, *_ in steps):
            continue
        for *_, j1, j2 in steps:
            added = b[j1:j2]
            spots = [i for i in range(len(out) - len(added) + 1) if out[i:i + len(added)] == added]
            if len(spots) != 1 or not any(re.search(r"\w", x) for x in added):
                break
            del out[spots[0]:spots[0] + len(added)]
        else:
            return ("\n" if by_line else "").join(out)
    return None


def take_out(current: str, edits: list[dict]) -> str | None:
    """The query without these edits, taken out one by one, latest first."""
    text = current
    for e in reversed(edits):
        if (text := undo_edit(text, e["before"], e["after"])) is None:
            return None
    return text


def stuck_under(current: str, chain: list[dict], edit: dict) -> list[dict]:
    """The later edits that have to come out with this one, because they changed the words it left; as few as possible, oldest first."""
    along = chain[chain.index(edit) + 1:]
    for later in list(along):
        fewer = [e for e in along if e is not later]
        if take_out(current, [edit, *fewer]) is not None:
            along = fewer
    return along


def _transplant(text: str, old: str, new: str, by_line: bool) -> str | None:
    """Apply the edit old -> new to a text that shares most of its lines, or most of its words, with old."""
    a, b, out = (t.split("\n") if by_line else _PIECE.findall(t) for t in (old, new, text))
    place: dict[int, int] = {}
    for i, j, size in SequenceMatcher(None, a, out, autojunk=False).get_matching_blocks():
        place.update((i + k, j + k) for k in range(size))
    cuts: list[tuple[int, int, list[str]]] = []
    for kind, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if kind == "equal":
            continue
        if i1 < i2:
            spots = [place.get(i) for i in range(i1, i2)]
            if None in spots or spots[-1] - spots[0] != i2 - i1 - 1:
                return None
            cuts.append((spots[0], spots[-1] + 1, b[j1:j2]))
            continue
        left, right = place.get(i1 - 1) if i1 else -1, place.get(i1, len(out) if i1 == len(a) else None)
        at = left + 1 if left is not None else right
        if at is None or (not by_line and right is not None and at != right):
            return None
        cuts.append((at, at, b[j1:j2]))
    for start, end, words in sorted(cuts, key=lambda c: c[:2], reverse=True):
        out[start:end] = words
    return ("\n" if by_line else "").join(out)


def chain_to(current: str, edits: list[dict]) -> list[dict]:
    """The edits that lead, text by text, to the query that runs now; oldest first. Read from the texts, not from clocks."""
    chain, text, left = [], current.strip(), list(edits)
    while found := next((c for c in left if c["after"].strip() == text), None):
        left.remove(found)
        chain.insert(0, found)
        text = found["before"].strip()
    return chain


def smallest_group(items: list, holds) -> list:
    """A part of the items for which `holds` is still true, and from which no single item can be left out (ddmin, Zeller and Hildebrandt 2002)."""
    pieces = 2
    while len(items) >= 2:
        size = max(len(items) // pieces, 1)
        parts = [items[i:i + size] for i in range(0, len(items), size)]
        if smaller := next((p for p in parts if holds(p)), None):
            items, pieces = smaller, 2
        elif len(parts) > 2 and (rest := next((r for p in parts if holds(r := [x for x in items if x not in p])), None)):
            items, pieces = rest, max(pieces - 1, 2)
        elif size == 1:
            break
        else:
            pieces = min(2 * pieces, len(items))
    return items


def turning_points(count: int, value, same) -> list[int]:
    """Which of `count` stacked edits change the answer, by bisection: value(i) is the answer after the first i edits.
    Needs about 2 * k * log2(count) answers for k such edits. Two edits that cancel each other out exactly stay hidden."""
    found: list[int] = []

    def look(low: int, high: int) -> None:
        if same(value(low), value(high)):
            return
        if high - low == 1:
            found.append(high - 1)
            return
        middle = (low + high) // 2
        look(low, middle)
        look(middle, high)
    look(0, count)
    return found
