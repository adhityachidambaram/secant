"""What Secant may read of a project, written down by its owner in secant.yaml. No path outside this file is opened."""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from schemas.problems import in_one_line


class ProjectError(ValueError):
    """The project cannot be read, with the reason in plain words."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Report(_Strict):
    job: str = Field(description="the dashboard or export people read")
    reads: str = Field(description="the table it shows")
    value: str | None = Field(None, description="the column that is checked; the first number when left out")
    deadline: str | None = Field(None, pattern=r"^\d\d:\d\d$")
    due_days_later: int = Field(0, ge=0, le=7, description="1 when the report for a day is due the next morning")


class Shared(_Strict):
    """What a job depends on together with others: jobs that share one of these can fail together."""

    region: str | None = None
    api: str | None = None
    account: str | None = None


class Project(_Strict):
    name: str = Field(pattern=r"^[A-Za-z0-9_\-]{1,60}$")
    report: Report
    warehouse: Path = Field(description="a DuckDB file, opened read-only")
    repo: Path = Path(".")
    models: str = Field("models", description="folder in the repository with one SELECT per file; the file name is the job and the table it writes")
    loaders: dict[str, list[str]] = Field(default_factory=dict, description="jobs that are not SQL, and the tables they write")
    files: dict[str, list[str]] = Field(default_factory=dict, description="for files outside models/: which jobs a change to them can affect; without an entry its reach is unknown")
    runs: Path | None = Field(None, description="job, day, status, start, error as .json, .jsonl or .csv")
    logs: list[Path] = Field(default_factory=list)
    telemetry: Path | None = Field(None, description="time,<node>_<measure>,... as .csv: readings of the services and jobs, node names as in loaders, models or shared")
    ledger: Path | None = Field(None, description="day,value as .csv: the total from an independent source")
    contract: Path | None = None
    past_incidents: Path | None = None
    shared: dict[str, Shared] = Field(default_factory=dict)
    history_days: int = Field(14, ge=3, le=90, description="days of rows and changes to copy")
    utc_offset: str = Field("+00:00", pattern=r"^[+-]\d\d:\d\d$", description="the clock of times written without an offset")
    root: Path = Field(Path("."), exclude=True)

    @field_validator("models")
    @classmethod
    def _inside_the_repository(cls, value: str) -> str:
        if Path(value).is_absolute() or ".." in Path(value).parts:
            raise ValueError("must be a folder inside the repository")
        return value.strip("/\\").replace("\\", "/")

    def at(self, path: Path) -> Path:
        full = path if path.is_absolute() else self.root / path
        if not full.exists():
            raise ProjectError(f"{path} is named in secant.yaml but does not exist")
        return full

    def local(self, value) -> str:
        """One clock for every source: the project's own wall clock, so that a day means the same thing everywhere."""
        text = value.isoformat() if isinstance(value, datetime) else str(value or "").strip().replace(" ", "T", 1).replace("Z", "+00:00")
        try:
            moment = datetime.fromisoformat(text)
        except ValueError:
            return ""
        if moment.tzinfo:
            hours, minutes = (int(x) for x in re.findall(r"\d\d", self.utc_offset))
            moment = moment.astimezone(timezone((-1 if self.utc_offset[0] == "-" else 1) * timedelta(hours=hours, minutes=minutes))).replace(tzinfo=None)
        return moment.isoformat(timespec="seconds")


def load_project(path: str | Path) -> Project:
    file = Path(path)
    file = file / "secant.yaml" if file.is_dir() else file
    if not file.is_file():
        raise ProjectError(f"{file} does not exist")
    try:
        raw = yaml.safe_load(file.read_text(encoding="utf-8-sig"))
        project = Project.model_validate(raw if isinstance(raw, dict) else {})
    except yaml.YAMLError as exc:
        raise ProjectError(f"{file.name} is not valid YAML: {str(exc).splitlines()[0]}") from exc
    except ValidationError as exc:
        raise ProjectError(f"{file.name}: {in_one_line(exc)}") from exc
    project.root = file.resolve().parent
    return project
