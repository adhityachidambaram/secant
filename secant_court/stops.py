"""Services that were stopped, killed or started, as they say themselves or as the machine that runs them says.

The second kind of line names the service in its text and comes from systemd, Podman, Docker, Kubernetes, Pacemaker or HAProxy. A service that was
stopped may write nothing itself, so these lines can be all there is. Texts are data: they are matched, never followed."""
from __future__ import annotations

import re

_NAME = r"([a-z][\w.@-]*[\w])"
_ABOUT = tuple((re.compile(pattern, re.I), down) for pattern, down in (
    (rf"\bcontainer (?:died|die|stop|kill|oom) \S+ \(.*?\bname={_NAME}", True),
    (rf"\bcontainer (?:start|restart) \S+ \(.*?\bname={_NAME}", False),
    (rf"^(?:stopping|stopped) {_NAME}(?:\.service| container)\b", True),
    (rf"^(?:starting|started) {_NAME}(?:\.service| container)\b", False),
    (rf"^{_NAME}\.service: (?:main process exited|failed with result|scheduled restart job)", True),
    (rf"\bactions: (?:stop|recover|restart|fence \(\w+\))\s+{_NAME}", True),
    (rf"\bactions: start\s+{_NAME}", False),
    (rf"\b(?:killing|stopping) container {_NAME}|\bcontainer {_NAME} failed (?:liveness|startup) probe|\brestarting failed container[ =]{_NAME}", True),
    (rf"\bbackend {_NAME} has no server available|\bserver {_NAME}/\S+ is down\b", True)))
_THING = r"(?:server|service|process|child|children|workers?|application|agent|daemon)"
_DOWN = re.compile(rf"\bSIG(?:TERM|KILL|INT|QUIT)\b|\bshutting down\b|\b{_THING}\b.{{0,30}}\b(?:stopped|exited|killed|terminated|died)\b|\b(?:stopping|terminating)\b.{{0,30}}\b{_THING}\b", re.I)
_UP = re.compile(rf"\bstarting up\b|\bstart(?:ing|ed)\b.{{0,30}}\b{_THING}\b|\b{_THING}\b.{{0,20}}\bstarted\b|\bstarted \w+ in [\d.]+ ?s|\blistening (?:on|at)\b", re.I)
_MAYBE = re.compile(r"st(?:op|art)|exit|kill|die|terminat|sig(?:term|int|quit)|shut|listen|\boom\b|failed with|scheduled|recover|fence|no server|is down|liveness", re.I)
_COPY = re.compile(r"(?:-(?:podman|docker))?[-:]\d+$|[-_](?:be|backend)$", re.I)  # the number of a copy, and the ending that proxies give to a group of servers
_NOT_ONE = re.compile(r"ip[-_:]?\d|.*[0-9a-f]{12}|(?:lib)?crun$|runc$|libpod", re.I)  # addresses, passing helpers named by a number, and what runs the containers


def about(text: str) -> tuple[str, bool] | None:
    """The service a machine writes about, and whether it went down (True) or came up."""
    for pattern, down in _ABOUT if _MAYBE.search(text) else ():
        if found := pattern.search(text):
            name = called(next(g for g in found.groups() if g))
            return None if _NOT_ONE.match(name) else (name, down)
    return None


def called(name: str) -> str:
    """The name of a service without the number of the copy that runs."""
    return _COPY.sub("", name)


def own(text: str) -> bool | None:
    """Does a service say that it goes down (True) or comes up (False)?"""
    if not _MAYBE.search(text):
        return None
    return True if _DOWN.search(text) else False if _UP.search(text) else None
