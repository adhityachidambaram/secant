"""One incident under investigation: the facts every stage reads, and the suspects they build up."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import health
from .bundle import Bundle
from .tolerance import UNMEASURED, tolerance
from .words import bond, only_gives, signature

SUPPORTS, CLEARED, NOT_TESTABLE = "SUPPORTS", "CLEARED", "NOT_TESTABLE"
STRONG = {"T3", "T3n", "T4", "T5", "T8", "T9"}
MECHANISM = ("T4", "T5", "T9", "LINK")
SHARED_BY = ("api", "region", "account")
USUAL_SPREADS = 3
WORDS_TIE = 2  # shared words from which a change is tied to an error; a single one is shared with harmless changes just as often


@dataclass(frozen=True)
class Effect:
    """One way to take a fault out on the copy. Several drafts are alternatives whose totals are averaged; scale and add correct the total."""

    how: str
    drafts: tuple[tuple[dict, ...], ...] = ()
    noise: float = 0.0  # how far such a total is usually off, as a share; 0 for an exact replay
    trials: int = 0  # on how many healthy days that was measured; 0 when it was not measured but computed
    scale: float = 1.0
    direct: bool = True  # the change itself is taken out, not only the damage found in a table
    mark: str = ""  # the never-seen values this takes out
    add: float = 0.0
    along: tuple[str, ...] = ()  # changes that have to come out together with this one, because they changed the words it left
    weight: float = 1.0  # how well this reading fits the rows themselves, against the other readings of the same table


@dataclass
class Suspect:
    """A recorded change, a shared dependency, a job that failed, or a rule the metric's owner wants tried.
    Each test leaves (outcome, reason in words)."""

    id: str
    kind: str
    target: str
    at: str
    summary: str
    evidence: str
    sub: str | None = None
    cid: str | None = None
    attr: str | None = None
    family: str | None = None
    sig: str | None = None
    tests: dict[str, tuple[str, str]] = field(default_factory=dict)
    verdict: str = "OPEN"
    explained_by: str | None = None
    strong: int = 0
    support: int = 0
    unplaced: bool = False
    model_link: bool = False
    reaches: list[str] = field(default_factory=list)  # jobs a file outside the lineage map can affect, as stated by the project's owner
    linked_job: str | None = None
    bond: float = 0.0  # how many words it shares with the error on that job
    alone: bool = False  # no other recorded change shares a word with the error
    fine_since: int = 0  # how often the failing jobs ran normally with this change in place
    bad_input: str | None = None
    moves_total: bool = False
    opposed: bool = False  # taking it out moves the total away from the ledger, and most belief lies in explanations that leave it in
    wrote: list[str] = field(default_factory=list)  # tables its job's own log says it wrote
    turn: int | None = None  # its place among the changes to look at first, when nothing but their time and what they touch tells them apart

    def says(self, test: str) -> str:
        return self.tests.get(test, ("",))[0]

    @property
    def words(self) -> str:
        """All a dependency is known by, for matching what other records say about it."""
        return f"{self.summary} {self.attr} {self.target}" if self.kind == "shared" else self.summary

    @property
    def has_mechanism(self) -> bool:
        return any(self.says(t) == SUPPORTS for t in MECHANISM if t != "LINK") or self.linked

    @property
    def linked(self) -> bool:
        """Its words and the error's say the same thing, or a model proposed so. One word in common is a hint, unless no other change has one."""
        return self.says("LINK") == SUPPORTS and (self.model_link or self.bond >= WORDS_TIE or (self.alone and self.bond >= 1))

    def symptom_of(self, cause: str) -> None:
        self.verdict, self.explained_by = "SYMPTOM", cause

    def symptom_of_input(self, table: str, why: str, note: str) -> None:
        """It was handed bad data: whoever wrote that table is closer to the cause."""
        self.bad_input = table
        self.symptom_of(f"input:{table} ({why})")
        self.tests["T7"] = ("SYMPTOM", note)


class Case:
    def __init__(self, b: Bundle, court: bool = True, disable: frozenset = frozenset(), proposed: dict | None = None,
                 model_may_settle: bool = False) -> None:
        self.b, self.court, self.disable = b, court, disable
        self.proposed, self.model_may_settle = proposed or {}, model_may_settle
        self.alert, self.day, self.node = b.alert, b.alert["day"], b.alert["node"]
        self.path = b.ancestors(self.node) | {self.node}
        self.report_inputs: list[str] = b.jobs[self.node]["inputs"]
        self.path_tables = {t for j in self.path for t in b.jobs[j]["inputs"] + b.jobs[j]["outputs"]}
        self.day_runs = [r for r in b.runs if r["day"] == self.day]
        # a run skipped because its upstream failed is a consequence: never evidence of a fault of its own
        self.bad_runs = [r for r in self.day_runs if r["status"] not in ("SUCCESS", "SKIPPED")]
        self.suspects: dict[str, Suspect] = {}
        self.expected: float = 1.0
        self.current: float | None = None
        self.reference = "independent ledger"
        self.usual_spread, self.history_days = 0.0, 0  # how far report and ledger differ on healthy days; without a ledger, how far the report varies
        # the replays: the number rebuilt with every change in place, the ways to take out each change or mend each table, and the repair found
        self.now: float | None = None
        self.unreproducible: str | None = None
        self.moved_on: list[str] = []  # steps whose stored tables stand in for a new run, because what they read has changed since the night
        self.no_longer: float | None = None  # what the copy gives for the day when it isn't what the report showed: its data is not that of the night any more
        self.time_conflict: dict[str, str] = {}  # changes whose recorded time and data disagree: never cleared, never certain
        self.parts: str | None = None  # report 7: the total agrees, but a part of it is gone or far off its share
        self.lone_witness: str | None = None  # report 7: the ledger agrees on a day far from the report's past, and may repeat its rows
        self.volume_day: str | None = None  # healthy days: the total moved with the number of real rows (a busy day, a holiday)
        self.parts_table: str | None = None
        self.parts_second: str | None = None  # report 9: a second table whose move made up for the part gone from parts_table
        self.parts_hard = False  # review S2: rows held twice, or a gone part made up by another: proof of a fault, not only a doubt
        self.ledger_strong = False  # the ledger is far from its own past and said to be unfinished, and no job says work was left out
        self.ledger_doubt: str | None = None  # a reason to doubt the ledger that is not enough to dismiss the alert: it caps certainty
        self.outdated = False  # the copy rebuilds the right number, the published one is an older build
        self.undos: dict[str, dict] = {}
        self.options: dict[str, list[Effect]] = {}
        self.undo_of: dict[str, str] = {}
        self.same_damage: dict[str, str] = {}
        self.mended: set[str] = set()
        self.look_for_pairs = False  # a second look, when the first one found no exact repair: changes that hide each other
        self.places: list[tuple[str, float]] = []  # services that could hold the fault, with the belief in each, while none of them is sure
        self.worlds = None
        self.repair = None
        self._targets: dict[tuple, list[str]] = {}

    @property
    def has_ledger(self) -> bool:
        """An independent number to judge by: the ledger, or the metric owner's own calculation."""
        return self.reference.startswith("independent")

    @property
    def gap(self) -> float | None:
        """Share of the expected total that is missing (negative: too much)."""
        observed = self.alert.get("observed")
        return None if observed is None or not self.expected else (self.expected - observed) / self.expected

    @property
    def allowed(self) -> float:
        """How far the report may be off, as a share. Without a ledger, as far as it strayed from its usual level on healthy days."""
        if self.has_ledger or "tolerance" in self.b.contract:
            return tolerance(self.b.contract, self.expected, self.history_days, self.usual_spread)
        return max(UNMEASURED, USUAL_SPREADS * self.usual_spread)

    @property
    def rebuilds_right(self) -> bool:
        """The copy rebuilds the right number as it is, so there is no gap for a replay to explain. Without a ledger only a missing report can be
        said to be rebuilt right, when the copy gives a usual number for it."""
        if self.outdated:
            return True
        missing = self.alert.get("observed") is None
        if self.now is None or not (self.has_ledger or missing):
            return False
        disputed = self.alert.get("kind") == "value_mismatch" and not missing
        return abs(self.now - self.expected) <= (0.0005 if disputed else self.allowed) * abs(self.expected)

    @property
    def known_wrong(self) -> bool:
        """The alert says the number is wrong and no ledger contradicts that: something is at fault, tested or not."""
        return self.alert.get("kind") == "value_mismatch" and not self.rebuilds_right

    @property
    def truth(self) -> str:
        return "ledger" if self.has_ledger else "usual level"

    @property
    def shown(self) -> float | None:
        """The number to explain: the one in the alert, or the one a later run put in its place."""
        seen = self.alert.get("observed")
        return self.current if seen is not None and self.current is not None and self.ran_again else seen

    @property
    def ran_again(self) -> list[str]:
        return sorted({r["job"] for r in self.day_runs if r["status"] == "SUCCESS" and r["start"] > self.alert["fired_at"]})

    @property
    def matches_reference(self) -> bool:
        return self.current is not None and bool(self.expected) and abs(self.current - self.expected) / abs(self.expected) < self.allowed

    def published(self, day: str) -> float | None:
        """The report's own number for a day."""
        return next((v for t in self.report_inputs if (v := self.b.day_total(t, day)) is not None), None)

    def abnormal(self, table: str) -> str | bool | None:
        return health.abnormal(self.b, table, self.day)

    def tied(self, change: Suspect, error: str, sig: str | None = None) -> bool | str:
        """True when the words match; "model" when only a model's proposal ties this change to this error."""
        if only_gives(change.summary, error):
            return False
        if bond(change.summary, error):
            return True
        return "model" if (sig or signature(error)) in self.proposed.get(change.cid, ()) else False

    def target_jobs(self, s: Suspect) -> list[str]:
        """The jobs a suspect acts on: itself, everyone who shares it, or the writers of the table it changed."""
        key = (s.id, s.target)
        if key not in self._targets:
            self._targets[key] = self._find_targets(s)
        return self._targets[key]

    def _find_targets(self, s: Suspect) -> list[str]:
        jobs = self.b.jobs
        if s.kind == "shared":
            return [j for j, m in jobs.items() if m.get(s.attr) == s.target]
        if s.reaches:
            return s.reaches
        if s.target in jobs:
            return [s.target]
        writers = self.b.producers(s.target)
        if writers or s.kind != "change" or "PLAT" in self.disable:
            return writers
        if users := [j for j, m in jobs.items() if s.target in [m.get(attr) for attr in SHARED_BY]]:
            return users
        # a platform-level change (a policy, a shared service) reaches the failing jobs whose errors name what it names
        return sorted({r["job"] for r in self.bad_runs if self.tied(s, r["error"])})

    def outputs(self, jobs: list[str]) -> list[str]:
        return [t for j in jobs for t in self.b.jobs[j]["outputs"]]

    def failing_users(self, s: Suspect) -> set[str]:
        """Jobs that share this dependency and failed the same way today."""
        users = set(self.target_jobs(s))
        return {r["job"] for r in self.bad_runs if r["job"] in users and signature(r["error"]) == s.family}

    def only_one_that_fits(self) -> Suspect | None:
        """A single word in common with the error is worth little while other changes share one as well. For the only change that does, it is enough."""
        hints = [s for s in self.suspects.values() if s.kind == "change" and s.verdict not in ("CLEARED", "SYMPTOM") and s.says("LINK") == SUPPORTS]
        s = hints[0] if len(hints) == 1 else None
        if s is None or s.linked or s.bond < 1:
            return None
        s.alone, s.tests["LINK"] = True, (SUPPORTS, f"{s.tests['LINK'][1].removesuffix(': a hint')}, and no other recorded change does")
        return s

    def by_verdict(self, *verdicts: str) -> list[Suspect]:
        return [s for s in self.suspects.values() if s.verdict in verdicts]
