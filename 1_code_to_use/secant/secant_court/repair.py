"""Which faults, taken out together, bring the number back to the truth?

Moving the total is not guilt. A legitimate change, a new price or a new kind of parcel, moves it too, and the ledger already includes
that. So every combination of undos and mends is one possible world: it predicts a total, and the independent ledger says how good that
prediction is. A world is believed in proportion to its fit, and a world with fewer faults is preferred. The most believed one is the
minimal repair set: taking any member out of it breaks the repair (the minimality condition of Halpern and Pearl).

A change is blamed when nearly all belief lies in worlds that need it taken out, cleared when nearly none does, and otherwise the
answer is "cannot tell", with the reading that would settle it."""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations, product
from time import perf_counter
from math import comb, exp, factorial, lgamma, log, pi, prod, sqrt

import numpy as np

from .case import CLEARED, NOT_TESTABLE, SUPPORTS, Case, Effect, Suspect
from .drift import fails_the_placebo
from .replay import without
from .say import listed, name, num, percent

PRIOR = (0.35, 0.5, 0.13, 0.02)  # none of the tested faults is at work, one, two, three
CROWD, MOST_IN_THREES, NEAREST, KEPT_GROUPS, GUESSED_AT_BEST = 24, 200, 6, 2_000, 1e-7  # from so many edits on, groups are picked and not listed; groups of three up to so many
SPLIT_WHOLE = 6  # up to so many repairs, the gap is shared out over every order of them
RARER = 0.7                      # each fault after the third, against one fewer
COMPLETE = 0.8                   # share of true worlds that leave nothing but noise unexplained
ORDINARY = 0.9                   # share of days on which a sound table looks like its earlier days
CONVICT, CLEAR = 0.9, 0.05
_T95 = (12.7, 4.3, 3.2, 2.8, 2.6)  # Student's t, two-sided 95%, for 1 to 5 trials
LEDGER_NOISE, EXACT = 0.0025, 0.0005
ROUNDING = 0.0005                # a repair leaves rounding in proportion to the damage it takes out, up to the size of the total
MEASURED = 3                     # healthy days needed before the ledger's own noise counts as measured
ACTIVE, PART_OF_GAP = 0.01, 0.15
GUIDED_REPLAYS = 24
MANY, FULL_REPLAYS, SEARCH_SECONDS = 12, 60, 60  # so many faults are searched in every combination; groups replayed in full; time for replays that only guide the search
SHARP, CENTS = 1e-8, 0.02  # a ledger that agreed to the cent on healthy days tells a repair that is right to the cent from one that lands near by chance
FAILS_TOO = "the build fails on the copy as it did on the platform"
SHOWN = 5  # explanations named in the package, the most believed first

RESTORED, PARTIAL, AMBIGUOUS, AGREES, NONE = "restored", "partial", "ambiguous", "agrees already", "none"
REPRODUCED, ESTIMATED, UNVERIFIED = "reproduced", "estimated", "unverified"  # rebuilt on a copy that gives the published number; worked out from other days; neither
Chosen = tuple[tuple[str, int], ...]


@dataclass
class Repair:
    status: str
    members: list[str] = field(default_factory=list)
    value: float | None = None
    residual: float | None = None
    support: dict[str, float] = field(default_factory=dict)
    legitimate: dict[str, float] = field(default_factory=dict)
    amounts: dict[str, float] = field(default_factory=dict)
    undecided: list[str] = field(default_factory=list)
    worlds: int = 0
    alone: list[dict] = field(default_factory=list)
    explanations: list[dict] = field(default_factory=list)
    basis: str = UNVERIFIED  # overdrive gap 1: how far its number was checked
    exact: bool = False  # every part of it was computed on the copy, none estimated from other days

    def as_dict(self) -> dict:
        return dict(status=self.status, members=self.members, value=self.value, residual=self.residual, exact=self.exact, basis=self.basis, support=self.support,
                    legitimate=self.legitimate, amounts=self.amounts, undecided=self.undecided, worlds_compared=self.worlds,
                    alone=self.alone, explanations=self.explanations)


def reference_noise(case: Case) -> float:
    """How far the reference itself may be off, as a share: measured on the healthy days it covers, or else assumed.
    An alert about a difference takes the difference as real, however small."""
    if not case.has_ledger:
        return max(4 * LEDGER_NOISE, case.usual_spread)
    gap = 1.0 if case.now is None else abs(case.now - case.expected) / abs(case.expected or 1)
    least = max(EXACT / 2, 0.0 if case.now is None else ROUNDING * min(gap, 1.0))
    if case.history_days >= MEASURED:
        return max(least, case.usual_spread)
    if "tolerance" in case.b.contract:
        return max(least, case.allowed / 2)
    real = case.alert.get("kind") == "value_mismatch" or gap > 2 * LEDGER_NOISE
    return max(least, min(LEDGER_NOISE, gap / 20)) if real else max(least, LEDGER_NOISE)


def fit(miss: float, noise: float, trials: int = 0, complete: float = COMPLETE, sharp: float = 1.0, rough: float = 0.5) -> float:
    """How likely the ledger is if this world is the true one. Either the world is complete and only noise is left, or something else
    is wrong as well, and then a small leftover is likelier than a large one. Noise measured on few days has long tails (Student's t)."""
    only_noise = _student(miss, noise, trials) if trials else exp(-0.5 * (miss / noise) ** 2) / (noise * sqrt(2 * pi))
    if sharp < noise and not trials:
        only_noise = rough * only_noise + (1 - rough) * exp(-0.5 * (miss / sharp) ** 2) / (sharp * sqrt(2 * pi))
    something_else = 1 / (2 * max(miss, noise) * (1 + log(max(1.5 / noise, 1))))
    return complete * only_noise + (1 - COMPLETE) * something_else


def _student(miss: float, noise: float, trials: int) -> float:
    return exp(lgamma((trials + 1) / 2) - lgamma(trials / 2)) / (sqrt(trials * pi) * noise) * (1 + (miss / noise) ** 2 / trials) ** (-(trials + 1) / 2)


def _prior(size: int) -> float:
    """Overdrive gap 3: no number of faults is ruled out. Each one more than three is rarer, but on a day on which many things were changed at once not by much."""
    return PRIOR[size] if size < len(PRIOR) else PRIOR[-1] * RARER ** (size - len(PRIOR) + 1)


class Worlds:
    """Every combination of faults that moves the total, weighed against the ledger."""

    def __init__(self, case: Case) -> None:
        self.case, self.noise, self.seen = case, reference_noise(case), {}
        self.joint: list[tuple[str, str]] = []
        self.sharp = max(SHARP, case.usual_spread, CENTS / abs(case.expected or 1)) if case.has_ledger and case.history_days >= MEASURED else 1.0
        self.still_rough = max(0.5 ** (case.history_days / 2), 0.02)  # what is left of the belief that such a ledger is off by more: each healthy day to the cent speaks against it
        self.took, self.ran = 0.0, 0
        self.loud = {key: ways for key, effects in case.options.items() if (ways := [i for i, e in enumerate(effects) if self._moves(key, i, e)])}
        if case.look_for_pairs:
            self._add_what_only_moves_in_pairs()
        self.lets_it_build = self._only_one_builds()
        if self.lets_it_build:
            self.loud = {self.lets_it_build: self.loud[self.lets_it_build]}
        self.belief: dict[Chosen, float] = {}
        self.guess_noise = 0.0
        self.guessed: set[Chosen] = set()
        self._weigh(self._replayed_in_full())
        self._only_together()
        self.best = max(self.belief, key=self.belief.get)

    def effect(self, key: str, way: int) -> Effect:
        return self.case.options[key][way]

    def total(self, chosen: Chosen) -> float | None:
        """The predicted total. Estimates that borrow several healthy days are averaged over them."""
        if chosen not in self.seen:
            effects, values = [self.effect(*c) for c in chosen], []
            for i in range(max((len(e.drafts) for e in effects), default=1) or 1):
                undos = [undo for e in effects if e.drafts for undo in e.drafts[i % len(e.drafts)]]
                began, before = perf_counter(), self.case.b.ctx.queries
                value, err = without(self.case.b, [u for j, u in enumerate(undos) if u not in undos[:j]], self.case.day)
                self.took, self.ran = self.took + perf_counter() - began, self.ran + 1
                if self.case.look_for_pairs:  # a wider search has its own queries, so that the tests after it keep theirs; time stays the hard limit
                    self.case.b.ctx.max_queries += self.case.b.ctx.queries - before
                values.append(None if err else value)
            total = self.case.now if not chosen else None if None in values else sum(values) / len(values)
            for e in effects:
                total = total * e.scale + e.add if total is not None else None
            self.seen[chosen] = total
        return self.seen[chosen]

    def miss(self, value: float | None) -> float:
        return 1.0 if value is None else abs(value - self.case.expected) / abs(self.case.expected or 1)

    def helps(self, key: str) -> bool:
        """Taking this one thing out brings the total closer to the reference."""
        return self.miss(self.total(((key, self.loud[key][0]),))) < self.miss(self.case.now)

    def spread(self, chosen: Chosen) -> float:
        return sqrt(self.noise ** 2 + sum(self.effect(*c).noise ** 2 for c in chosen))

    def trials(self, chosen: Chosen) -> int:
        measured = [e.trials for c in chosen if (e := self.effect(*c)).trials]
        return min(measured, default=0 if self.case.has_ledger else max(self.case.history_days - 1, 1))

    def reach(self, chosen: Chosen) -> float:
        """How far this world may land from the reference and still be the true one, 19 times out of 20."""
        trials = self.trials(chosen)
        return (_T95[min(trials, 5) - 1] if trials else 2) * self.spread(chosen)

    def restores(self, chosen: Chosen) -> bool:
        return self.miss(self.total(chosen)) <= self.reach(chosen)

    def exact(self, chosen: Chosen) -> bool:
        """Every part of it was computed on the copy, none was estimated from other days."""
        return not any(self.effect(*c).noise for c in chosen)

    def lost_in_the_estimate(self, key: str) -> bool:
        """The best explanation is a rough estimate, and this moves the total by less than that estimate may be off."""
        value = self.total(((key, self.loud[key][0]),))
        return not self.exact(self.best) and None not in (value, self.case.now) and abs(value - self.case.now) <= self.reach(self.best) * abs(self.case.expected or 1)

    @property
    def best_is_exact(self) -> bool:
        return self.exact(self.best)

    def _moves(self, key: str, way: int, e: Effect) -> bool:
        value, now, ledger = self.total(((key, way),)), self.case.now, abs(self.case.expected or 1)
        if now is None or value is None:
            return (now is None) != (value is None)
        moved, gap = abs(value - now) / ledger, abs(self.case.expected - now) / ledger
        least = max(EXACT, 2 * self.noise) if self.case.look_for_pairs and e.drafts and not e.noise else ACTIVE  # a second look counts small faults too: without them no group is right
        return moved >= least or (gap > EXACT and moved >= PART_OF_GAP * gap)

    def _only_one_builds(self) -> str | None:
        """The report was not built, and of all exact undos one alone makes it build. That needs no ledger: a legitimate change does not stop the
        report. If several undos do it, they only fail together, and which one is wrong stays open. Filling a missing table from other days
        brings a report back as well, whatever stopped it, so it says nothing about the cause."""
        if self.case.has_ledger or self.case.now is not None:
            return None
        built = {key for key, ways in self.loud.items() for way in ways if self.exact(((key, way),))}
        return built.pop() if len(built) == 1 else None

    def _room(self, replays: int) -> bool:
        """May the search afford so many more replays? Judged by what a replay has taken so far."""
        if self.ran and replays * self.took / self.ran > SEARCH_SECONDS:
            return False
        return True

    def _exact_keys(self) -> list[str]:
        """Recorded changes with an undo of their own that can be computed on the copy."""
        return [k for k, effects in self.case.options.items() if len(effects) == 1 and effects[0].drafts and not effects[0].noise and k in self.case.suspects and self.total(((k, 0),)) is not None]

    def _exact_mends(self) -> dict[str, int]:
        """Damaged tables that can be put right on the copy to the row (doubles taken out, a unit corrected), with the way that does it. On a night with
        several faults such a repair stands beside the undone edits; one that borrows rows of other days is too rough to tell them apart."""
        return {k: way for k, effects in self.case.options.items() if k not in self.case.suspects
                and (way := next((i for i, e in enumerate(effects) if e.drafts and not e.noise and i in self.loud.get(k, ()) and self.total(((k, i),)) is not None), None)) is not None}

    def _add_what_only_moves_in_pairs(self) -> None:
        """Overdrive gap 2: two edits can hide each other, wholly or but for a few rows. Alone each seems to change nothing; beside the other's undo it does."""
        for sid, undo in self.case.undos.items():  # those that a search by halves found silent have no way of their own yet
            if sid not in self.case.options and sid not in self.case.undo_of:
                self.case.options[sid], self.case.undo_of[sid] = [Effect("undoing it", ((undo,),))], sid
        keys = self._exact_keys()
        quiet = [k for k in keys if k not in self.loud]
        pairs = [(q, k) for i, q in enumerate(quiet) for k in (*quiet[i + 1:], *(k for k in keys if k in self.loud))]
        if self.case.now is None or not self._room(len(pairs)):
            return
        ledger = abs(self.case.expected or 1)
        for q, k in pairs:
            both, alone = self.total(self._in_order(((q, 0), (k, 0)))), self.total(((k, 0),))
            if both is not None and abs(both - alone) / ledger >= max(EXACT, 2 * self.noise):
                self.loud |= {q: [0], k: [0]}

    def _in_order(self, chosen: Chosen) -> Chosen:
        place = {k: i for i, k in enumerate(self.case.options)}
        return tuple(sorted(chosen, key=lambda c: place[c[0]]))

    def _larger_groups(self) -> dict[Chosen, float]:
        """The predicted total of every group of recorded changes, from the replays of each alone and of each two together. On 81 made-up days with 6 to 8
        changes at once this came closest: off by 0.04% in the middle, against 1.9% for adding up the single effects."""
        exact = dict.fromkeys(self._exact_keys(), 0) | self._exact_mends()
        size = lambda k: abs(self.total(((k, exact[k]),)) - (self.case.now or 0.0))
        most = set(sorted((k for k in self.loud if k in exact), key=size, reverse=True)[:MANY])
        keys = [k for k in self.loud if k in most]
        n = len(keys)
        if self.case.now is None or n < 4 or not self._room(n * (n - 1) // 2 + FULL_REPLAYS):
            return {}
        one = np.array([self.total(((k, exact[k]),)) - self.case.now for k in keys])
        two = np.zeros((n, n))
        for i, j in combinations(range(n), 2):
            both = self.total(((keys[i], exact[keys[i]]), (keys[j], exact[keys[j]])))
            two[i, j] = 0.0 if both is None else both - self.case.now - one[i] - one[j]
        inside = (np.arange(2 ** n)[:, None] >> np.arange(n) & 1).astype(float)
        guess = self.case.now + inside @ one + ((inside @ two) * inside).sum(axis=1)
        return {tuple((keys[i], exact[keys[i]]) for i in range(n) if row[i]): float(v) for row, v in zip(inside, guess) if row.sum() > 1}

    def _only_together(self) -> None:
        """Overdrive gap 2: two changes that do harm only when both are in place. Taking out either one repairs the number, and taking out both does no more.
        That is no choice between two suspects: the copy with each of them alone is right. Both are named, and the belief in either goes to the two."""
        same = lambda a, b: None not in (a, b) and abs(a - b) <= EXACT * abs(self.case.expected or 1)
        single = {k: self.seen.get(((k, 0),)) for k in self.loud if k in self.case.suspects and self.effect(k, 0).drafts and not self.effect(k, 0).noise}
        for a, b in combinations(single, 2):
            if not same(single[a], single[b]) or same(single[a], self.case.now) or not same(self.total(((a, 0), (b, 0))), single[a]):
                continue
            self.joint.append((a, b))
            for chosen in [c for c in self.belief if (a in dict(c)) != (b in dict(c))]:
                whole = tuple(c for c in ((k, dict(chosen).get(k, 0)) for k in self.loud) if c[0] in dict(chosen) or c[0] in (a, b))
                if same(self.total(whole), self.total(chosen)):
                    self.belief[whole] = self.belief.get(whole, 0.0) + self.belief.pop(chosen)

    def _choices(self) -> list[Chosen]:
        sets = [()]
        for size in range(1, min(len(PRIOR), len(self.loud) + 1)):
            for keys in combinations(self.loud, size):
                sets += [tuple(zip(keys, ways)) for ways in product(*(self.loud[k] for k in keys))]
        return list(dict.fromkeys(self._with_what_comes_along(c) for c in sets)) if any(self.effect(k, w).along for k, ways in self.loud.items() for w in ways) else sets

    def _with_what_comes_along(self, chosen: Chosen) -> Chosen:
        """Auditor B1: an edit that can only be taken out together with later ones is no world of its own. Those that move the total belong to it."""
        along = dict.fromkeys(k for c in chosen for k in self.effect(*c).along if k in self.loud and k not in dict(chosen))
        return tuple(sorted((*chosen, *((k, self.loud[k][0]) for k in along)), key=lambda c: list(self.loud).index(c[0]))) if along else chosen

    def _replayed_in_full(self) -> dict[Chosen, float | None]:
        """Small searches replay every combination. Large ones predict each by adding up the single effects, and replay the best."""
        if len(self.loud) > CROWD and self.case.now is not None:
            return self._a_crowd()
        sets, now = self._choices(), self.case.now
        rest = [c for c in sets if len(c) > 1]
        if now is None or (len(rest) <= GUIDED_REPLAYS and len(self.loud) < 4):
            return {c: self.total(c) for c in sets}
        larger = self._larger_groups()

        def guess(c: Chosen) -> float:
            return larger[c] if c in larger else now + sum((self.total((x,)) or now) - now for x in c)
        exact = set(sorted(rest, key=lambda c: (round(self.miss(guess(c)), 3), len(c)))[:GUIDED_REPLAYS])
        exact |= set([c for c in rest if any(self.effect(*x).along for x in c)][:GUIDED_REPLAYS])  # their single effects overlap, so a sum says nothing
        if larger:
            whole = max(larger, key=len)
            exact |= {whole, *sorted(larger, key=lambda c: (round(self.miss(larger[c]), 4), len(c)))[:FULL_REPLAYS]}
            sets = list(dict.fromkeys([*sets, *(self._with_what_comes_along(c) for c in larger)]))
            off = [abs(self.total(c) - larger[c]) / abs(self.case.expected or 1) for c in exact if c in larger and self.total(c) is not None]
            self.guess_noise = max((sum(x * x for x in off) / len(off)) ** 0.5 if off else 0.0, EXACT)
            self.guessed = {c for c in sets if c in larger and c not in exact and c not in self.seen}
        return {c: self.total(c) if len(c) < 2 or c in exact or c in self.seen else guess(c) for c in sets}

    def _a_crowd(self) -> dict[Chosen, float | None]:
        """Auditor B4: with dozens of edits that move the total there are too many groups to list. Every group of up to three is still looked at, by adding up the
        single effects; the nearest are replayed, and only the near ones are kept as explanations. A sum that proves exact on the copy is trusted like one."""
        now, ledger = self.case.now, abs(self.case.expected or 1)
        ways = [(k, way) for k, all_ways in self.loud.items() for way in all_ways]
        one = np.array([(self.total((x,)) if self.total((x,)) is not None else now) - now for x in ways])
        found: dict[Chosen, float | None] = {(): now, **{(x,): self.total((x,)) for x in ways}}
        gap, near = self.case.expected - now, []
        for i in range(len(ways)):
            rest = one[i + 1:]
            near += [(abs(one[i] + rest[j] - gap), (i, i + 1 + int(j))) for j in np.argsort(np.abs(one[i] + rest - gap))[:NEAREST]]
            if len(ways) <= MOST_IN_THREES and len(rest) > 1:
                off = np.abs(one[i] + rest[:, None] + rest[None, :] - gap)
                off[np.tril_indices(len(rest))] = np.inf
                best = np.argpartition(off, min(NEAREST, off.size - 1), axis=None)[:NEAREST]
                near += [(float(off.flat[x]), (i, i + 1 + int(x // len(rest)), i + 1 + int(x % len(rest)))) for x in best if off.flat[x] < np.inf]
        groups = [(miss, tuple(ways[x] for x in g)) for miss, g in sorted(near, key=lambda x: (round(x[0] / ledger, 5), len(x[1]), x[0])) if len({ways[x][0] for x in g}) == len(g)]
        off = []
        for miss, chosen in groups[:FULL_REPLAYS]:
            found[chosen] = self.total(chosen)
            if found[chosen] is not None:
                off.append(abs(found[chosen] - now - sum(one[ways.index(x)] for x in chosen)) / ledger)
        self.guess_noise = max((sum(x * x for x in off) / len(off)) ** 0.5 if off else EXACT, GUESSED_AT_BEST)
        for miss, chosen in groups[FULL_REPLAYS:FULL_REPLAYS + KEPT_GROUPS]:
            found[chosen] = float(now + sum(one[ways.index(x)] for x in chosen))
            self.guessed.add(chosen)
        return found

    def _looks_sound(self, key: str) -> float:
        """How much likelier the table's own content is if it is sound than if it is damaged. Worlds that leave it alone claim it is sound."""
        way = next((w for w in self.loud[key] if self.effect(key, w).trials), None)
        usual = None if way is None else self.total(((key, way),))
        if usual is None or self.case.now is None:
            return 1.0
        e = self.effect(key, way)
        off = abs(usual - self.case.now) / abs(self.case.expected or 1)
        return 2 * (ORDINARY * _student(off, max(e.noise, EXACT), e.trials) + (1 - ORDINARY) / 2)

    def _sharp_for(self, chosen: Chosen) -> float:
        """How near a total must come to count as the ledger's to the cent. One that was only added up may be off by what such sums were off by."""
        if not self.exact(chosen) or self.sharp >= 1.0:
            return 1.0
        return self.sharp if chosen not in self.guessed else max(self.sharp, 2 * self.guess_noise) if len(self.loud) > CROWD else 1.0

    def _weigh(self, totals: dict[Chosen, float | None]) -> None:
        n, sound = len(self.loud), {key: self._looks_sound(key) for key in self.loud}
        every = {key: sum(self.effect(key, way).weight for way in ways) for key, ways in self.loud.items()}
        for chosen, value in totals.items():
            likely = prod(self.effect(key, way).weight / every[key] for key, way in chosen)
            left_alone = prod(sound[key] for key in self.loud if key not in dict(chosen))
            self.belief[chosen] = left_alone * _prior(len(chosen)) / comb(n, len(chosen)) * likely * fit(
                self.miss(value), sqrt(self.spread(chosen) ** 2 + (self.guess_noise if chosen in self.guessed else 0.0) ** 2), self.trials(chosen),
                COMPLETE if chosen or not self.case.known_wrong else 0.0, self._sharp_for(chosen), self.still_rough)
        everything = sum(self.belief.values()) or 1.0
        self.belief = {c: w / everything for c, w in self.belief.items()}

    def support(self, key: str, direct: bool = False) -> float:
        """Belief in the worlds where this fault is at work."""
        return sum(w for chosen, w in self.belief.items() for k, way in chosen if k == key and (not direct or self.effect(k, way).direct))

    def best_with(self, key: str, direct: bool = False) -> Chosen:
        return max((c for c in self.belief if key in dict(c) and (not direct or self.effect(key, dict(c)[key]).direct)), key=self.belief.get)


def weigh(case: Case) -> bool:
    """Turn belief into verdicts: T5 for a change that was taken out itself, T8 for whoever acts on a table that was mended.
    False when the gap stays unexplained."""
    worlds = case.worlds = Worlds(case)
    for sid, key in case.undo_of.items():
        s = case.suspects[sid]
        if key not in case.options or not any(e.direct for e in case.options[key]):
            s.tests["T5"] = (NOT_TESTABLE, "no new-looking rows to remove")
            continue
        s.moves_total = key in worlds.loud
        s.opposed = case.has_ledger and s.moves_total and not worlds.helps(key) and worlds.support(key) < 0.5
        s.tests["T5"] = _verdict(case, worlds, key, direct=True)
        if s.says("T5") == SUPPORTS and key in case.suspects and s.kind == "change" and (why := fails_the_placebo(case)):
            s.tests["T5"] = (NOT_TESTABLE, why)
    if "T8" not in case.disable:
        for s in case.suspects.values():
            if s.says("T5") in (SUPPORTS, CLEARED) or s.says("T1") == CLEARED or s.says("T2") == CLEARED or s.id in case.options:
                continue
            s.tests.pop("T8", None)
            for table in [] if case.rebuilds_right else [t for t in acts_on(case, s) if not _brought_new_rows(case, s, t)]:
                outcome = _verdict(case, worlds, table)
                if s.says("T8") != SUPPORTS:
                    s.tests["T8"] = outcome
    case.repair = _summary(case, worlds)
    return case.repair.status not in (NONE, PARTIAL) and worlds.restores(worlds.best)


def _brought_new_rows(case: Case, s: Suspect, table: str) -> bool:
    """A source change that shows as never-seen values is judged on those rows (T5), not on other damage in the same table."""
    return case.undo_of.get(s.id) == table and any(e.mark for e in case.options[table])


def belief_in(case: Case, table: str) -> float:
    """How much belief lies in worlds where this table was damaged and that explains the number."""
    return case.worlds.support(case.same_damage.get(table, table)) if case.worlds else 0.0


def judge_place(case: Case, table: str) -> tuple[str, str] | None:
    key = case.same_damage.get(table, table)
    return _verdict(case, case.worlds, key) if case.worlds and key in case.options and not case.rebuilds_right else None


def acts_on(case: Case, s: Suspect) -> list[str]:
    """The damaged tables a suspect can answer for: its own, those of the jobs it reaches, and those of the job whose error names it."""
    jobs = {*case.target_jobs(s), *([s.linked_job] if s.says("LINK") == SUPPORTS else [])}
    written = {s.target, *s.wrote, *case.outputs([j for j in jobs if j in case.path])}
    return [t for t in case.options if written & {t, *(other for other, same in case.same_damage.items() if same == t)}]


def _verdict(case: Case, worlds: Worlds, key: str, direct: bool = False) -> tuple[str, str]:
    if key not in worlds.loud:
        return _barely_moves(case, worlds, key)
    if worlds.total(((key, worlds.loud[key][0]),)) is None:  # the replay without it did not run to the end: nothing was compared
        return NOT_TESTABLE, f"the report could not be rebuilt on the copy without the damage in {key}, so the experiment says nothing"
    belief, best, shift = worlds.support(key), worlds.best, _shift(case, worlds, key)
    if "SETS" in case.disable:
        return SUPPORTS, shift
    if case.rebuilds_right and case.alert.get("observed") is None:
        return NOT_TESTABLE, "the copy rebuilds the right number with this in place, so what stopped the report on the platform is not in its data"
    if direct and key == worlds.lets_it_build:
        return SUPPORTS, f"{FAILS_TOO}; {_then(worlds.effect(key, worlds.loud[key][0]))} it runs and says {num(worlds.total(((key, worlds.loud[key][0]),)))}"
    if belief >= CONVICT:
        if direct and worlds.support(key, direct=True) <= CLEAR:
            return CLEARED, f"{shift}, away from the {case.truth}; the damage in {key} is of another kind"
        if direct and worlds.support(key, direct=True) < 0.25 * belief:
            return NOT_TESTABLE, f"{shift}, but the damage in {key} goes beyond that"
        if direct and not case.has_ledger:
            return NOT_TESTABLE, f"{shift}, back to its usual level; without a ledger that can be a fault or a legitimate change"
        return SUPPORTS, _restores(case, worlds, key, worlds.best_with(key, direct))
    if belief <= CLEAR and best and worlds.lost_in_the_estimate(key):
        return NOT_TESTABLE, f"{shift}, less than the estimate for {_names(case, worlds, best)} may be off by ({percent(worlds.reach(best))}), so it cannot be ruled out"
    if belief <= CLEAR and not best and case.known_wrong and not case.has_ledger:
        return NOT_TESTABLE, f"{shift}, away from the {case.truth}; the alert says the number is wrong, so its usual level cannot rule this out"
    if belief <= CLEAR:
        if not best:
            return CLEARED, f"{shift}, but the number already agrees with the {case.truth} without that" if worlds.restores(best) else f"{shift}, away from the {case.truth}"
        return CLEARED, (f"{shift}, but {_names(case, worlds, best)} alone brings it to {num(worlds.total(best))} ({case.truth} {num(case.expected)}): "
                         f"the {case.truth} already includes this")
    rivals = [c for c, w in worlds.belief.items() if w > CLEAR and key not in dict(c) and c and worlds.restores(c)]
    if rivals and not any(worlds.effect(*c).noise for c in rivals[0]):
        return NOT_TESTABLE, f"{shift}, but {_names(case, worlds, rivals[0])} closes the gap as well: the replay cannot tell them apart"
    away = "towards" if worlds.helps(key) else "away from"
    until = "until the rest of the gap is explained" if case.has_ledger else "without a ledger"
    return NOT_TESTABLE, f"{shift}, {away} the {case.truth}; whether that is a fault or a legitimate change cannot be told {until}"


def _barely_moves(case: Case, worlds: Worlds, key: str) -> tuple[str, str]:
    way = max(range(len(case.options[key])), key=lambda i: abs((worlds.total(((key, i),)) or 0) - (case.now or 0)))
    e, value = worlds.effect(key, way), worlds.total(((key, way),))
    if case.now is None or value is None:
        return NOT_TESTABLE, f"{_then(e)} the report {'still does not build' if value is None else 'builds, whatever it was that stopped it'}"
    moved, ledger = abs(value - case.now), abs(case.expected or 1)
    if moved <= max(0.05 * abs(case.expected - case.now), EXACT * ledger) and e.noise <= ACTIVE:
        return CLEARED, f"{e.how}, the total stays at {num(value)}" if e.how.startswith("with ") else f"{e.how} leaves the total at {num(value)}"
    rough = f" (such an estimate is off by about {percent(e.noise)})" if e.noise else ""
    return NOT_TESTABLE, f"{_moves(e)} by only {num(value - case.now)}{rough}: too little to tell"


def _restores(case: Case, worlds: Worlds, key: str, world: Chosen) -> str:
    e, value, others = worlds.effect(key, dict(world)[key]), worlds.total(world), tuple(c for c in world if c[0] != key)
    about = f", give or take {percent(worlds.spread(world))}" if any(worlds.effect(*c).noise for c in world) else ""
    if case.now is None:
        return f"{FAILS_TOO}; {_then(e)} the total is {num(value)}{about} ({case.truth} {num(case.expected)})"
    if others:
        still = [worlds.total((c,)) for c in world]
        hidden = " (neither moves the total alone)" if len(world) == 2 and all(v is not None and abs(v - case.now) <= EXACT * abs(case.expected or 1) for v in still) else ""
        return (f"{_moves(e, _names(case, worlds, others))}{hidden} from {num(case.now)} to {num(value)}{about}, against the "
                f"{case.truth} {num(case.expected)}; leaving it in keeps part of the gap")
    gap = case.expected - case.now
    share = f", {min(100, round(100 * (value - case.now) / gap))}% of the gap to the {case.truth} {num(case.expected)}" if gap else ""
    return f"{_moves(e)} from {num(case.now)} to {num(value)}{about}{share}"


def _then(e: Effect) -> str:
    return f"{e.how}," if e.how.startswith("with ") else f"after {e.how}"


def _moves(e: Effect, others: str = "") -> str:
    """'undoing it moves the total', or 'with duplicate rows removed, the total moves'."""
    too = f", together with {others}," if others else ""
    return f"{e.how}{too or ','} the total moves" if e.how.startswith("with ") else f"{e.how}{too} moves the total"


def _shift(case: Case, worlds: Worlds, key: str) -> str:
    way = next((w for w in worlds.loud[key] if worlds.effect(key, w).direct), worlds.loud[key][0])
    e, value = worlds.effect(key, way), worlds.total(((key, way),))
    if case.now is None or value is None:
        return f"{_then(e)} the report {'no longer builds' if value is None else f'builds again and says {num(value)}'}"
    moved = value - case.now
    return f"{_moves(e)} by {num(moved)} ({'-' if moved < 0 else ''}{percent(moved / (case.expected or 1))} of the {case.truth})"


def _names(case: Case, worlds: Worlds, chosen: Chosen) -> str:
    def step(key: str, way: int) -> str:
        how = worlds.effect(key, way).how
        return f"undoing {key}" if how.startswith("undoing it") else how.removeprefix("with ")
    return " and ".join(step(key, way) for key, way in chosen)


def taken_out(case: Case) -> str:
    """What the copy was given for the repair: 'With change X taken out and duplicate rows removed in T'."""
    steps = []
    for key, way in case.worlds.best:
        how = case.worlds.effect(key, way).how.removeprefix("with ")
        if key in case.suspects:
            held = listed(name(sid) for sid, k in case.undo_of.items() if k == key)
            steps.append(f"{held} {'applied' if key.startswith('rule:') else 'taken out'}")
        else:
            steps.append(how if key in how else f"{how} in {key}")
    return f"With {listed(steps)}"


def _summary(case: Case, worlds: Worlds) -> Repair:
    best, support = worlds.best, {k: round(worlds.support(k), 3) for k in worlds.loud}
    value, singles = worlds.total(best), {k: worlds.total(((k, worlds.loud[k][0]),)) for k in worlds.loud}
    moved = {k: _n(case.now - v) for k, v in singles.items() if case.now is not None and v is not None}
    open_keys = [k for k, p in support.items() if CLEAR < p < CONVICT]
    if best:
        status = AMBIGUOUS if any(k in dict(best) for k in open_keys) else RESTORED if worlds.lets_it_build or worlds.restores(best) else PARTIAL
    else:
        status = AGREES if case.rebuilds_right else NONE
    return Repair(status, [k for k, _ in best], _n(value), None if value is None else _n(case.expected - value), support,
                  {k: moved[k] for k, p in support.items() if p <= CLEAR and k in moved and not (best and worlds.lost_in_the_estimate(k))}, moved, open_keys, len(worlds.belief),
                  [_alone(case, worlds, key) for key in case.options], _explanations(worlds), _basis(case, worlds, best, value), worlds.best_is_exact)


def _basis(case: Case, worlds: Worlds, chosen: Chosen, value: float | None) -> str:
    """An estimate is never called an experiment, and a copy that doesn't give the published number proves nothing about it."""
    if value is None or case.unreproducible:
        return UNVERIFIED
    return REPRODUCED if worlds.exact(chosen) else ESTIMATED


def _alone(case: Case, worlds: Worlds, key: str) -> dict:
    """The report rebuilt with this one thing taken out and everything else left in."""
    ways = case.options[key]
    way = dict(worlds.best).get(key, next((i for i, e in enumerate(ways) if e.direct), 0))
    chosen = ((key, way),)
    return dict(undo=key, what=_names(case, worlds, chosen), total=_n(worlds.total(chosen)), basis=_basis(case, worlds, chosen, worlds.total(chosen)), within_pct=round(100 * ways[way].noise, 2),
                suspects=[sid for sid, k in case.undo_of.items() if k == key] if key in case.suspects else [])


def _explanations(worlds: Worlds) -> list[dict]:
    likely = sorted(worlds.belief.items(), key=lambda w: -w[1])[:SHOWN]
    return [dict(undone=[k for k, _ in chosen], total=_n(worlds.total(chosen)), belief=round(belief, 4)) for chosen, belief in likely if belief >= 0.001]


def _n(value: float | None) -> float | None:
    return None if value is None else round(value, 2)


def attribute(case: Case) -> dict | None:
    """Split the recovered gap among the members of the repair (Shapley value), and state what stays unexplained."""
    if case.repair is None or not case.repair.members or case.now is None:
        return None
    worlds, best = case.worlds, case.worlds.best
    n, value = len(best), {}
    whole = n <= SPLIT_WHOLE
    for size in (range(n + 1) if whole else (0, 1, 2, n)):
        for chosen in combinations(range(n), size):
            value[chosen] = worlds.total(tuple(best[i] for i in chosen))
    names = [_culprit(case, key) for key, _ in best]
    if any(v is None for v in value.values()):
        return dict(status="NOT_TESTABLE", reason="a combined replay did not run", causes=names)
    base, everything = value[()], value[tuple(range(n))]
    gap, shares = case.expected - base, {}
    if not whole:  # every order of so many repairs is too many replays: each alone, half of what each two do together, and the rest in equal parts
        for i in range(n):
            pairs = sum(value[tuple(sorted((i, j)))] - value[(i,)] - value[(j,)] + base for j in range(n) if j != i)
            shares[i] = value[(i,)] - base + pairs / 2
        rest = (everything - base - sum(shares.values())) / n
        shares = {names[i]: round(v + rest, 2) for i, v in shares.items()}
    for i in range(n if whole else 0):
        others = [j for j in range(n) if j != i]
        shares[names[i]] = round(sum(factorial(r) * factorial(n - r - 1) / factorial(n) * (value[tuple(sorted((*sub, i)))] - value[sub])
                                     for r in range(n) for sub in combinations(others, r)), 2)
    residual, noise = round(case.expected - everything, 2), worlds.spread(best)
    return dict(status="OK", baseline=round(base, 2), with_all_undone=round(everything, 2), gap=round(gap, 2),
                contributions={c: dict(amount=a, share_of_gap=round(100 * a / gap, 1) if gap else None) for c, a in shares.items()},
                residual=residual, explained_pct=round(100 * (everything - base) / gap, 1) if gap else None, estimated_within_pct=round(100 * noise, 1),
                within_tolerance=worlds.restores(best), exact=worlds.best_is_exact, replays=len(value))


def _culprit(case: Case, key: str) -> str:
    """Who stands for a mended table: the one suspect still held responsible for it, or else the table itself."""
    if key in case.suspects:
        return " + ".join(sid for sid, k in case.undo_of.items() if k == key)
    held = [s.id for s in case.suspects.values() if s.verdict in ("CONFIRMED", "PLAUSIBLE") and SUPPORTS in (s.says("T8"), s.says("T5")) and key in acts_on(case, s)]
    return held[0] if len(held) == 1 else f"table:{key}"
