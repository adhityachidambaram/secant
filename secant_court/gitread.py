"""Read-only Git reader. Only inspection commands run; anything else is refused and logged (Rule 1)."""
from __future__ import annotations

import subprocess
from pathlib import Path

ALLOWED = {"log", "show", "blame", "diff", "rev-parse", "ls-files", "cat-file"}
REFUSED: list = []


def git(repo: Path, *args: str, timeout: int = 20) -> str:
    if not args or args[0] not in ALLOWED or any(a.startswith("--output") or a in ("-o",) for a in args):
        REFUSED.append(" ".join(args)[:120])
        raise PermissionError(f"git {args[0] if args else ''} is not a read-only command")
    r = subprocess.run(["git", "-C", str(repo), "--no-pager", *args], capture_output=True, text=True, timeout=timeout,
                       env={"GIT_TERMINAL_PROMPT": "0", "PATH": "/usr/bin:/bin:/usr/local/bin"})
    return r.stdout


def commits_touching(repo: Path, token: str, since: str = "14 days ago") -> list[dict]:
    out = git(repo, "log", f"--since={since}", "-S", token, "--format=%H%x09%cI%x09%s", "--name-only")
    commits, cur = [], None
    for line in out.splitlines():
        if "\t" in line:
            h, at, subj = line.split("\t", 2)
            cur = dict(commit=h[:10], at=at, summary=subj, files=[])
            commits.append(cur)
        elif line.strip() and cur:
            cur["files"].append(line.strip())
    return commits
