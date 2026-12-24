"""Read-only Git. Only commands that inspect run, with hooks, external helpers, locks and the network switched off."""
from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .project import ProjectError

ALLOWED = {"log", "cat-file", "rev-parse", "ls-tree"}
_OFF = ("-c", "core.fsmonitor=false", "-c", f"core.hooksPath={os.devnull}", "-c", "protocol.allow=never")
_WRITES_A_FILE = ("--output", "-o", "--exec", "--ext-diff", "--textconv")
_RECORD, _FIELD = "\x1e", "\x1f"
LARGEST_FILE = 400_000


@dataclass
class Commit:
    id: str
    at: str
    summary: str
    files: list[tuple[str, str | None, str | None]] = field(default_factory=list)
    """(path, text before, text after); None where the file did not exist."""


class Git:
    def __init__(self, repo: Path, seconds: int = 30) -> None:
        self.repo, self.seconds, self.refused = Path(repo).resolve(), seconds, []

    def run(self, *args: str, feed: bytes | None = None) -> bytes:
        if not args or args[0] not in ALLOWED or any(a.startswith(_WRITES_A_FILE) for a in args[1:]):
            self.refused.append(" ".join(args)[:120])
            raise PermissionError(f"git {args[0] if args else ''} is not on the read-only list")
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env |= dict(GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        try:
            done = subprocess.run(["git", *_OFF, "-c", f"safe.directory={self.repo.as_posix()}", "-C", str(self.repo), "--no-pager", *args],
                                  input=feed, stdin=None if feed is not None else subprocess.DEVNULL, capture_output=True, timeout=self.seconds, env=env)
        except FileNotFoundError as exc:
            raise ProjectError("git is not installed") from exc
        except subprocess.TimeoutExpired as exc:
            raise ProjectError(f"git {args[0]} took longer than {self.seconds} s") from exc
        if done.returncode:
            raise ProjectError(f"git {args[0]} failed: {done.stderr.decode('utf-8', 'replace').strip()[:160]}")
        return done.stdout

    def text(self, *args: str) -> str:
        return self.run(*args).decode("utf-8", "replace")

    def texts(self, names: list[str]) -> dict[str, str | None]:
        """Many file versions ("commit:path") in one call; None for a version that does not exist or is too large to be a query."""
        names, found, at = [n for n in names if "\n" not in n], {}, 0
        if not names:
            return {}
        out = self.run("cat-file", "--batch", feed="".join(f"{n}\n" for n in names).encode())
        for name in names:
            end = out.index(b"\n", at)
            head, at = out[at:end].split(b" "), end + 1
            if head[-1] == b"missing" or head[1] != b"blob":
                found[name] = None
                at += 0 if head[-1] == b"missing" else int(head[2]) + 1
                continue
            size = int(head[2])
            found[name] = out[at:at + size].decode("utf-8", "replace").replace("\r\n", "\n") if size <= LARGEST_FILE else None
            at += size + 1
        return found


def commits(git: Git, since: str, until: str) -> list[Commit]:
    """What landed on the current branch, oldest first. A merge counts as one change at the time it was merged, because that is when it took effect."""
    raw = git.text("log", "--first-parent", "-m", "--no-renames", "--no-ext-diff", "--no-textconv", f"--since={since}", f"--until={until}",
                   "--name-only", f"--format={_RECORD}%H{_FIELD}%cI{_FIELD}%s", "-z")
    found = []
    for record in raw.split(_RECORD)[1:]:
        head, _, names = record.partition("\0")
        full, at, summary = head.strip("\n").split(_FIELD, 2)
        found.append((full, Commit(full[:10], at, summary), [n.strip("\n") for n in names.split("\0") if n.strip("\n")]))
    versions = git.texts([f"{full}{parent}:{path}" for full, _, paths in found for path in paths for parent in ("^", "")])
    for full, commit, paths in found:
        commit.files = [(path, versions.get(f"{full}^:{path}"), versions.get(f"{full}:{path}")) for path in paths]
    return [commit for _, commit, _ in reversed(found)]


def files_now(git: Git, folder: str) -> dict[str, str]:
    """The files that are committed now: what has not been committed is not a recorded change."""
    paths = [p for p in git.text("ls-tree", "-r", "-z", "--name-only", "HEAD", "--", f"{folder}/").split("\0") if p]
    return {p: t for p, t in ((n.split(":", 1)[1], t) for n, t in git.texts([f"HEAD:{p}" for p in paths]).items()) if t is not None}
