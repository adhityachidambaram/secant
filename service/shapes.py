"""What goes in and out of the API. Unknown fields are refused on the way in."""
from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from schemas.approval_package import ApprovalPackage

Role = Literal["viewer", "investigator", "approver", "admin"]
Status = Literal["waiting", "approved", "rejected", "sent_back", "fixed", "not_fixed"]
RunState = Literal["queued", "running", "quiet", "incident", "verified", "failed"]


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class SignIn(_In):
    name: str = Field(min_length=1, max_length=60)
    password: str = Field(min_length=1, max_length=200)


class NewPassword(_In):
    old: str = Field(min_length=1, max_length=200)
    new: str = Field(min_length=10, max_length=200)


class NewUser(_In):
    name: str = Field(pattern=r"^[\w.\- ]{2,60}$")
    role: Role
    password: str = Field(min_length=10, max_length=200)


class UserChange(_In):
    role: Role | None = None
    active: bool | None = None


class NewProject(_In):
    file: str = Field(min_length=1, max_length=400, description="path of a secant.yaml, or of its folder, on the computer the service runs on")


class CheckRequest(_In):
    day: date | None = Field(None, description="the newest business day when left out")


class HandedFile(_In):
    path: str = Field(min_length=1, max_length=260, description="name inside the upload; folders are kept")
    content: str = Field(description="the bytes of the file in base64")


class Upload(_In):
    files: list[HandedFile] = Field(min_length=1, max_length=200)


class Described(_In):
    description: str = Field("", max_length=20_000, description="what happened, in one's own words; it is read like any other evidence")


class Decision(_In):
    ticket: str = Field(min_length=20, max_length=80)
    decision: Literal["approve", "reject", "send_back"]
    reason: str = Field(min_length=1, max_length=2000)
    plan_hash: str = Field(pattern=r"^[0-9a-f]{64}$")


class Me(BaseModel):
    name: str
    role: Role
    may: list[str]
    csrf: str = Field(description="send it back as X-CSRF-Token with every request that changes something")


class User(BaseModel):
    id: int
    name: str
    role: Role
    active: bool
    created_at: str


class Run(BaseModel):
    id: int
    kind: Literal["check", "verify"]
    project: str
    incident_id: str | None
    day: str | None
    state: RunState
    message: str | None
    created_at: str
    finished_at: str | None


class Project(BaseModel):
    id: int
    name: str
    added_at: str
    last_run: Run | None


AssetKind = Literal["server", "virtual machine", "container", "database", "other"]


class NewAsset(_In):
    name: str = Field(min_length=1, max_length=60, pattern=r"^[A-Za-z0-9][A-Za-z0-9.-]*$", description="letters, digits, dots and hyphens, as the server is called elsewhere")
    kind: AssetKind = "server"
    note: str = Field("", max_length=300)


class Uses(_In):
    uses: list[int] = Field(max_length=100, description="the servers this one needs to do its work")


class Latest(BaseModel):
    measure: str
    words: str
    unit: str
    at: str
    value: float


class Asset(BaseModel):
    id: int
    name: str
    kind: AssetKind
    note: str
    added_at: str
    state: Literal["live", "silent", "never"] = Field(description="never: no reading has arrived yet")
    last_at: str | None
    latest: list[Latest]
    open_signals: int
    uses: list[int]


class NewKey(BaseModel):
    asset: Asset
    key: str = Field(description="shown this once; only its hash is kept")


class Course(BaseModel):
    measure: str
    words: str
    unit: str
    limit: float | None
    usual: float | None = Field(description="the middle of what this server kept in the time shown; null with too few readings")
    points: list[tuple[float, float]] = Field(description="seconds since 1970 and value; thinned, but never a spike left out")


class Courses(BaseModel):
    since: float
    until: float
    courses: list[Course]


class ServerSignal(BaseModel):
    id: int
    asset_id: int
    asset: str
    measure: str
    words: str
    unit: str
    method: Literal["limit", "usual range", "steady growth", "silence"]
    severity: Literal["HIGH", "MEDIUM", "LOW"]
    text: str
    value: float | None
    usual: float | None
    together: list[str] = Field(description="measures of the same server that went up and down with it; that says nothing about cause")
    opened_at: str
    last_at: str
    closed_at: str | None
    run_id: int | None
    incident_id: str | None


class OneReading(_In):
    measure: str = Field(pattern=r"^[a-z][a-z0-9-]{0,39}$")
    at: float = Field(description="seconds since 1970")
    value: float


class Collected(_In):
    readings: list[OneReading] = Field(max_length=2000)


class Taken(BaseModel):
    taken: int
    refused: int
    why: str | None


class Example(BaseModel):
    name: str
    title: str


class Intake(BaseModel):
    id: str
    largest_file: int
    most_bytes: int
    most_files: int


class TakenFile(BaseModel):
    path: str = Field(description="the name it was kept under")
    bytes: int
    sha256: str = Field(description="checksum of what arrived; compare it with your own")
    kind: str
    readable: bool = Field(description="false when Secant knows it can't read this kind of file")
    note: str
    same_as: str | None = Field(description="an earlier file of this intake with the same content")


class SortedFile(BaseModel):
    file: str
    kind: str
    status: Literal["processed", "partially processed", "corrupted", "unsupported", "irrelevant", "needs a person"]
    note: str
    bytes: int | None


class Place(BaseModel):
    file: str
    line: int


class Moment(BaseModel):
    at: str
    kind: Literal["alert", "change", "run", "failure", "error", "reading"]
    part: str
    what: str
    where: Place | None = Field(description="the line of a handed-in file that holds these words; null when a search didn't find them")


class Part(BaseModel):
    id: str
    kind: Literal["report", "job", "table", "service"]
    state: Literal["ok", "failed", "skipped", "abnormal", "unknown"]
    why: str | None
    layer: int


class OddReading(BaseModel):
    part: str
    measure: str
    text: str
    usual: float
    since: str | None
    points: list[tuple[float, float]] = Field(description="seconds since 1970 and value, thinned to what a small chart can show")


class Breakdown(BaseModel):
    source: Literal["files", "practice", "project"]
    refused: str | None = Field(description="why no incident could be made of the files; then only the files are listed")
    files: list[SortedFile]
    more_files: int
    understood: dict[str, int] = Field(description="how many records of each kind were recognised")
    moments: list[Moment]
    more_moments: int
    parts: list[Part]
    links: list[tuple[str, str]]
    links_are: Literal["stated", "assumed", "unknown"]
    readings: list[OddReading] = Field(description="readings that left their usual range")
    readings_seen: int
    assumed: list[str]
    not_used: list[str]
    missing: list[str]


class IncidentLine(BaseModel):
    id: str
    number: str = Field(description="INC, the year it was opened, and a count")
    owner: str | None
    comments: int
    project: str
    day: str
    status: Status
    version: int
    headline: str
    severity: str
    band: str
    verdict: str
    root: str | None
    opened_at: str
    updated_at: str


class Found(BaseModel):
    title: str
    kind: Literal["playbook", "incident"]
    link: str
    excerpt: str
    score: float


class PastDecision(BaseModel):
    version: int
    decision: Literal["approve", "reject", "send_back"]
    reviewer: str
    reason: str
    plan_hash: str
    at: str


class PastCheck(BaseModel):
    run_id: int
    status: Literal["FIXED", "NOT_FIXED", "CANNOT_TELL"]
    checks: list[dict[str, Any]]
    at: str


class Incident(IncidentLine):
    live: bool = Field(description="false for files that were handed in: there is no platform to read again")
    shown_version: int
    versions: list[int]
    run_id: int = Field(description="the run that produced the shown version")
    package: ApprovalPackage = Field(description="the full package; the text of each piece of evidence is left out here and read on its own")
    picture: dict[str, Any] = Field(description="pipeline graph, totals and tables by day, runs and edits, as drawn on the incident page")
    must_open: list[str] = Field(description="evidence an approver has to open before approving")
    obstacle: str | None = Field(description="why nobody can approve this package, if there is a reason")
    decisions: list[PastDecision]
    checks_after: list[PastCheck]
    similar: list[Found]


LinkKind = Literal["same cause", "came from", "related"]


class NewOwner(_In):
    owner: str | None = Field(max_length=60, description="the name of an account, or null for nobody")


class NewComment(_In):
    text: str = Field(min_length=1, max_length=4000, pattern=r"\S")


class NewLink(_In):
    other: str = Field(min_length=1, max_length=200, description="the number of the other incident, such as INC-2026-000001")
    kind: LinkKind


class SeenNotes(_In):
    upto: int = Field(ge=0)


class HandOver(BaseModel):
    owner: str | None
    by: str
    at: str


class Comment(BaseModel):
    id: int
    who: str
    text: str
    version: int = Field(description="the version of the answer it was written about")
    at: str


class Alike(BaseModel):
    incident_id: str
    number: str
    headline: str
    day: str
    status: Status


class LinkedIncident(Alike):
    id: int
    kind: LinkKind
    back: bool = Field(description="the link was made on the other incident")
    by: str
    at: str


class Desk(BaseModel):
    """Everything people added to an incident. None of it is evidence."""
    number: str
    owner: str | None
    people: list[str] = Field(description="who could own it: everybody with the right to investigate")
    history: list[HandOver]
    comments: list[Comment]
    links: list[LinkedIncident]
    alike: list[Alike] = Field(description="other incidents of the same project where Secant named the same cause, not linked yet")


class Note(BaseModel):
    id: int
    incident_id: str
    number: str
    headline: str
    text: str
    at: str
    read_at: str | None


class Notes(BaseModel):
    unread: int
    notes: list[Note]


class LessKnown(BaseModel):
    """The answer of the same engine when one source is left out."""
    key: str
    what: str
    outcome: Literal["same", "weaker", "stronger", "none", "place", "other", "misled"]
    verdict: str
    root: str | None
    band: Literal["HIGH", "MEDIUM", "LOW"]
    says: str


class Without(BaseModel):
    """What would have been said if less had been known. The first row leaves nothing out."""
    state: Literal["none", "running", "done", "failed"]
    version: int
    planned: int
    at: str | None = None
    engine: str | None = None
    repeated: bool | None = Field(None, description="the same plan came out again, to the last character")
    engine_changed: bool | None = Field(None, description="the stored answer was made by another version of the engine")
    rows: list[LessKnown]


class Review(BaseModel):
    ticket: str = Field(description="works once, for this person, this incident and this version")
    version: int
    plan_hash: str
    must_open: list[str]
    expires_at: str
    obstacle: str | None


class Evidence(BaseModel):
    id: str
    kind: str
    taint: Literal["untrusted", "computed"]
    detail: Any


class Decided(BaseModel):
    decision: str
    reviewer: str
    reason: str
    plan_hash: str
    package_id: str
    at: str
    note: str


class AuditLine(BaseModel):
    id: int
    at: str
    actor: str
    action: str
    object: str
    detail: dict[str, Any]


class AuditPage(BaseModel):
    first_broken_line: int | None = Field(description="the first line whose seal does not fit; null when the log is whole")
    found: int = Field(description="how many lines of the whole log fit what was asked")
    people: list[str] = Field(description="everybody who is named as the one who did something")
    actions: list[str] = Field(description="every kind of thing the log holds")
    lines: list[AuditLine]


class Health(BaseModel):
    ok: bool
    database_version: int
    level: int
    runs_waiting: int


class Score(BaseModel):
    """How one version did on one set of incidents that were built with a known cause."""
    n: int
    right: int
    right_95: tuple[float, float] = Field(description="95% interval of the share that is right")
    settled_right: int = Field(description="right, at MEDIUM or HIGH confidence")
    settled_wrong: int
    innocent_blamed: int
    fault_cleared: int
    both_named: int = Field(description="of the incidents with two causes, those where both were named")
    both_n: int


class BandScore(BaseModel):
    band: Literal["HIGH", "MEDIUM", "LOW"]
    n: int
    right: int
    n_without_ledger: int
    right_without_ledger: int


class GroupScore(BaseModel):
    name: str
    n: int
    right: int
    settled_right: int
    settled_wrong: int
    right_without_ledger: int


class WithoutTest(BaseModel):
    test: str | None = Field(description="the test that was switched off; null for the whole engine, `every test` for none left")
    n: int
    right: int
    settled_wrong: int


class PartScore(BaseModel):
    name: str
    n: int
    right: int


class Ranked(BaseModel):
    """How often each method put the service that was really broken first, or among its first three."""
    name: str
    n: int
    secant: int
    secant_three: int
    baro: int
    baro_three: int


class BlindTest(Ranked):
    right_95: tuple[float, float]


class PublicFailures(BaseModel):
    source: str
    systems: list[Ranked]
    faults: list[Ranked]
    blind: list[BlindTest] = Field(description="failures the ranking rule had never seen when it was frozen")


class Benchmarks(BaseModel):
    """docs/results/summary.json, written by `python -m bench.publish tables` from the other files beside it."""
    seed: int
    engine: str
    with_ledger: Score
    without_ledger: Score
    bands: list[BandScore]
    groups: list[GroupScore]
    switched_off_seed: int
    switched_off: list[WithoutTest]
    cloud: list[PartScore]
    formats: list[PartScore]
    public: PublicFailures
    tests_at: str
    tests_passed: int
    tests_failed: int


class VersionGroup(BaseModel):
    name: str
    n: int
    right: int
    settled_right: int
    settled_wrong: int
    innocent_blamed: int
    median_seconds: float
    slowest_seconds: float


class VersionScore(BaseModel):
    """One version of the engine on one set of incidents, with or without a ledger. The group `all` is all of them."""
    key: str
    name: str
    ledger: bool
    seed: int
    engine: str
    groups: list[VersionGroup]


class DetectorScore(BaseModel):
    """One way to notice an odd day, on series that were made up. Without a fault, what counts is how often it raised an alarm for nothing."""
    series: str
    fault: str | None
    detector: str
    n: int
    false_alarms_per_100_days: float | None
    seen: float | None
    median_day: float | None


class Seconds(BaseModel):
    middle: float
    slowest: float


class SpeedRow(BaseModel):
    shipments_a_day: int
    rows_copied: int
    models: int
    suspects: int
    replays: int
    read_seconds: Seconds
    investigate_seconds: Seconds
    right: bool


class MethodScore(BaseModel):
    way: str
    model: str | None
    n: int
    right: int
    confidently_wrong: int
    seconds: float
    tokens: int


class HealthyServers(BaseModel):
    detector: str
    first_days: float = Field(description="signals a day on one healthy server while it is being learned")
    later: float


class FaultSeen(BaseModel):
    fault: str
    detector: str
    n: int
    seen: int
    within_minutes: int
    median_minutes: float | None


class LiveScore(BaseModel):
    """The live detector on made-up servers, see docs/live_signals.md."""
    seed: int
    servers: int
    learning_days: int
    healthy: list[HealthyServers]
    faults: list[FaultSeen]


class MoreBenchmarks(BaseModel):
    """Versions side by side, ways to notice, speed, and language models on the same incidents. From the files in docs/results/."""
    versions: list[VersionScore]
    healthy_days: int
    detection: list[DetectorScore]
    speed: list[SpeedRow]
    methods: list[MethodScore]
    live: LiveScore | None


class Problem(BaseModel):
    error: str
    reference: str = Field(description="the same number is in the service's log")
