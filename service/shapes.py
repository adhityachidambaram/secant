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


class Problem(BaseModel):
    error: str
    reference: str = Field(description="the same number is in the service's log")
