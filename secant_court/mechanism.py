"""What a change did, and whether that could produce an error: the mechanism, not the shared words.

An error line says what went wrong in a kind of failure (a key was missing, a caller was refused, a lock was held, access was denied...). A
change says what it did (moved a limit, rotated a key, changed how a field is read, added a dashboard...). A change can be the cause only when what
it did can produce that kind of failure. Words that the change's title shares with the error count for nothing on their own: a dashboard for
"permission denied" cannot deny anything, and "Bump the http client" can break parsing without naming a single field.
"""
from __future__ import annotations

import re

ANY = "any"

# kinds of failure, read from error lines
FAILURES: dict[str, re.Pattern] = {
    "data": re.compile(r"\b(key ?error|type ?error|value ?error|attribute ?error|index ?error|null ?pointer|nil pointer|none ?type|undefined|"
                       r"cannot (parse|decode|convert|read property)|pars(e|ing) (error|failed)|unmarshal|deserializ\w*|serializ\w*|malformed|invalid (json|format|input|value)|"
                       r"schema|missing (field|column|key)|unexpected (token|type|field)|not a number|nan\b|overflow|encoding|unicode)\b", re.I),
    "refused": re.compile(r"\b(too many requests|rate.?limit\w*|throttl\w*|429|quota|over capacity|back ?pressure|shed\w*|request limit)\b", re.I),
    "contention": re.compile(r"\b(locked|deadlock\w*|lock wait|lock timeout|could not obtain lock|serializ\w* failure|write conflict|busy|contention|single writer)\b", re.I),
    "access": re.compile(r"\b(permission|denied|forbidden|unauthori[sz]ed|unauthenticated|401|403|access|credential\w*|token|api.?key|signature|certificate|tls|ssl|expired)\b", re.I),
    "slow": re.compile(r"\b(time.?out|timed out|deadline|latency|slow|took \d+|504|gateway|exceed\w*)\b", re.I),
    "connection": re.compile(r"\b(connection (refused|reset|closed)|refused|unreachable|no route|dns|resolve|econn\w*|broken pipe|remote ?disconnected|503|unavailable|pool exhausted)\b", re.I),
    "resource": re.compile(r"\b(out of memory|oom\w*|memory|heap|killed|exit code 137|disk (full|space)|no space|too many open files|file descriptors|cpu)\b", re.I),
}

# what a change does, read from its title (and its type), and the kinds of failure that can follow
ACTS: list[tuple[re.Pattern, set[str]]] = [
    (re.compile(r"\b(upgrad\w*|bump\w*|dependenc\w*|librar\w*|lock ?file|framework|runtime|sdk|client version|base image|rollback|roll back|revert\w*|rewrite|refactor\w*|migrat\w*)\b", re.I), {ANY}),
    (re.compile(r"\b(pars\w*|serializ\w*|deserializ\w*|decod\w*|encod\w*|schema|field\w*|column\w*|format\w*|type\w*|model\w*|payload|contract|response shape|json|protobuf|float|integer|string|null\w*|optional|rename\w*|remove\w* .*(field|column|key))\b", re.I), {"data"}),
    (re.compile(r"\b(rate|limit\w*|quota\w*|throttl\w*|concurren\w*|burst|requests per|qps|rps|batch size|retr(y|ies)|backoff|poll\w*)\b", re.I), {"refused", "slow", "connection"}),
    (re.compile(r"\b(database|db|store|storage|sqlite|session store|transaction\w*|isolation|writer\w*|index\w*|table\w*|replica\w*|shard\w*|lock(s|ing|ed)?\b(?! ?file))\b", re.I), {"contention", "slow", "data", "connection"}),
    (re.compile(r"\b(key|keys|credential\w*|secret\w*|token\w*|password\w*|certificat\w*|cert|tls|ssl|iam|role\w*|permission\w*|scope\w*|auth\w*|oauth|rotat\w*|service account|polic(y|ies)|acls?|allow.?lists?|deny.?lists?|whitelist\w*|blacklist\w*|rbac|grant\w*|revok\w*|restrict\w*|privileg\w*)\b", re.I), {"access", "connection"}),
    (re.compile(r"\b(time.?out\w*|deadline\w*|pool\w*|connection\w*|keep.?alive|proxy|route\w*|routing|dns|endpoint\w*|load balanc\w*|network|mesh|sidecar|synchronous|blocking|lookup\w*|call\w* to)\b", re.I), {"slow", "connection", "refused"}),
    (re.compile(r"\b(memory|heap|cache\w*|buffer\w*|worker\w*|thread\w*|process\w*|replica count|scale\w*|cpu|resource\w*|requests and limits|gc|garbage|in.memory|rounds|hash\w*)\b", re.I), {"resource", "slow", "contention"}),
    (re.compile(r"\b(feature flag|flag|toggle|enable\w*|disable\w*|turn\w* (on|off)|config\w*|setting\w*)\b", re.I), {"data", "refused", "slow", "connection", "access"}),
]
# what cannot make a running service fail: words, looks, records about the system, checks that run elsewhere
INERT = re.compile(r"\b(dashboard\w*|panel\w*|chart\w*|graph\w*|doc\w*|readme|runbook\w*|comment\w*|typo\w*|copy|wording|translat\w*|footer|banner|text|"
                   r"lint\w*|test\w*|ci\b|pipeline badge|changelog|log (level|format|retention|message\w*|lines?)|logging|retention|metric names?|label\w* on metrics|"
                   r"trac(e|es|ing) sampl\w*|annotat\w*|board\w*|alert\w*|monitor\w*|paging|on.?call|owner\w*|codeowners|description\w*)\b", re.I)
_TOOLING = re.compile(r"\b(lint\w*|test\w*|ci\b|docs?\b|documentation|readme|changelog|formatter|pre-?commit)\b", re.I)  # tools that never run in production


def failures(lines: list[str]) -> set[str]:
    """The kinds of failure that a service's own error lines show."""
    return {k for line in lines for k, p in FAILURES.items() if p.search(line)}


def acts(change: dict) -> set[str] | None:
    """The kinds of failure that what this change did could cause: an empty set when it cannot touch a running service, None when its title does
    not say what it did. A title may do several things ("Add a dashboard and lower the rate limit"): each part counts on its own, and a part about
    looks, records or checks does nothing to what runs, whatever else it names."""
    found: set[str] = set()
    inert = False
    for part in _PARTS.split(str(change.get("summary") or "")):
        if not part.strip():
            continue
        hits = sorted((h.start(), h.end(), i) for i, (p, _) in enumerate(ACTS) for h in p.finditer(part))
        # review F7: an inert word that only qualifies what follows ("text column", "test provider") does not make the part inert, and a part that
        # opens by doing something to what runs ("Parse ...", "Upgrade ...") acts whatever it names after
        start = len(part) - len(part.lstrip())
        lone = [m for m in INERT.finditer(part) if m.start() == start or not any(0 <= h[0] - m.end() <= 1 for h in hits)]  # an opening inert word is the verb: "Graph ..."
        opens = bool(hits) and hits[0][0] == start and (ACTS[hits[0][2]][1] != {ANY} or not _TOOLING.search(part))
        if lone and not opens:
            inert = True
            continue
        # in a compound such as "database password" or "session cache", the last word says what was changed: the earlier one only says whose
        kept = [h for j, h in enumerate(hits) if not any(o[0] > h[0] and 0 <= o[0] - h[1] <= 1 and o[2] != h[2] for o in hits[j + 1:])]
        for _, _, i in kept:
            found |= ACTS[i][1]
    return found if found else (set() if inert else None)


_PARTS = re.compile(r"\s+and\s+|;|,\s+(?=[a-z]+ )|\s+then\s+", re.I)


_TOKEN = re.compile(r"[A-Za-z_][\w.\-]*[A-Za-z0-9]|\d+(?:\.\d+)?\s*(?:ms|s|m|h|mb|gb|kb|%)?", re.I)
_COMMON = {"true", "false", "none", "null", "yes", "no", "on", "off", "the", "and", "for", "with", "from", "to", "of", "in", "a", "an", "is"}


def recorded(change: dict) -> tuple[str, str]:
    """What the change recorded as changed: the old and new text (before and after, or the two sides of its diff)."""
    return str(change.get("before") or ""), str(change.get("after") or "")


def keys(change: dict) -> str:
    """The names of the settings or fields the change recorded, as words: the strongest description of what it did."""
    old, new = recorded(change)
    names = re.findall(r"([A-Za-z_][\w.\-]*)\s*[:=]", f"{old}\n{new}")
    return " ".join(dict.fromkeys(n.replace("_", " ").replace(".", " ").replace("-", " ") for n in names))


_COMMENT = re.compile(r"(#|//|--\s).*$|/\*.*?\*/", re.M | re.S)
_QUOTED = re.compile(r"[\"'`]([^\"'`\n]{2,80})[\"'`]")


def _particular(w: str, quoted: set[str]) -> bool:
    """Review R1: a value counts only when it is particular: a number, an id, a path or a name with its own marks, or a quoted setting.
    An everyday word ("requests", "database") ties nothing: errors are full of them."""
    w = w.strip()
    return bool(re.search(r"\d", w) or re.search(r"\w[_./:\\-]\w", w) or re.search(r"[a-z][A-Z]", w) or w.lower() in quoted)


def echoed(change: dict, errors: list[str], loose: bool = False) -> str | None:
    """A value the change brought in (in its new side, not its old, and not in a comment) that the errors repeat: the strongest tie between a
    change and errors, when the value is particular."""
    old, new = (_COMMENT.sub(" ", side) for side in recorded(change))
    if not new.strip():
        return None
    quoted = {q.strip().lower() for q in _QUOTED.findall(new)}
    was = {w.lower() for w in _TOKEN.findall(old)}
    brought = [w for w in dict.fromkeys(_TOKEN.findall(new)) if w.lower() not in was and w.lower() not in _COMMON and len(w.strip()) >= 2 and _particular(w, quoted)]
    lines = [e.lower() for e in errors]
    named = {k for k in re.split(r"\s+", keys(change).lower()) if len(k) >= 3}
    for w in brought:
        here = rf"(?<![\w.]){re.escape(w.strip().lower())}(?![\w])"
        found = [line for line in lines if re.search(here, line)]
        if not found:
            continue
        if _BARE_NUMBER.match(w.strip()):  # review S1: 500, 30 or 100 stand in many error lines by chance
            if all(re.search(_STATUS + here, line) for line in found):
                continue  # a status code, never a setting's value
            if not any(named and all(k in line for k in named) for line in found) and not (loose and _rare(w.strip(), found)):
                continue  # the line must also name the setting the number belongs to (report 10: or, for a lead only, be a rare number)
        return w.strip()
    return None


def _rare(value: str, lines: list[str]) -> bool:
    """Report 10: a number that rarely stands in an error line by chance: with its unit in the line too, or with three or more figures that are
    not a round number and not an HTTP status."""
    number = re.match(r"\d+(?:\.\d+)?", value)[0]
    unit = value[len(number):].strip().lower()
    if unit and any(re.search(rf"(?<![\w.]){re.escape(number)}\s*{re.escape(unit)}\b", line) for line in lines):
        return True
    figures = number.replace(".", "").lstrip("0")
    return len(figures) >= 3 and len(figures.rstrip("0")) >= 2 and not (number.isdigit() and 100 <= int(number) <= 599)


_BARE_NUMBER = re.compile(r"^\d+(?:\.\d+)?\s*(?:ms|s|m|h|mb|gb|kb|%)?$", re.I)
_STATUS = r"\b(status|http|code|answered|returned|replied|error)\W{0,3}"


def fit(change: dict, kinds: set[str]) -> int | None:
    """How well what the change did fits these kinds of failure: 2 when it does a specific thing that can produce them, 1 when it changes so much
    (an upgrade, a migration, a rewrite) that it could produce anything, 0 when it could not, None when its title does not say what it did."""
    named = keys(change)
    from_keys = acts(dict(summary=named)) if named else None
    did = from_keys if from_keys is not None else acts(change)  # what it recorded as changed outweighs its title; the title speaks only when the keys say nothing
    if did is None:
        return None
    if did & kinds:
        return 2
    return 1 if ANY in did else 0
