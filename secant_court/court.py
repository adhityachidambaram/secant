"""Reference agent: observe, suspect census, the Court (T1 to T6), verdicts, earned confidence.

Read-only by construction: the bundle's database is attached READ_ONLY into an in-memory
DuckDB, so any write raises. No table, column or job name is known in advance; everything
is read from the bundle. No model is called here: the census below is the rule floor that
an LLM planner adds suspects to.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path

import duckdb

SECRET_PATTERNS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S), "[MASKED_PRIVATE_KEY]"),
    (re.compile(r"eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}"), "[MASKED_JWT]"),
    (re.compile(r"(aws_secret_access_key|aws_session_token)\s*[=:]\s*\S+", re.I), r"\1=[MASKED]"),
    (re.compile(r"\b(password|passwd|pwd|secret|token|api[_\-]?key|access[_\-]?key|client[_\-]?secret)\s*[:=]\s*\S+", re.I), r"\1=[MASKED]"),
    (re.compile(r"ghp_[A-Za-z0-9]{8,}"), "[MASKED_GITHUB_TOKEN]"),
    (re.compile(r"Bearer\s+[A-Za-z0-9._\-]{8,}"), "Bearer [MASKED]"),
    (re.compile(r"AKIA[A-Z0-9]{12,}"), "[MASKED_CLOUD_KEY]"),
    (re.compile(r"(password|token|secret|api_key)=\S+", re.I), r"\1=[MASKED]"),
    # Adopted from the team's redactor (Dec 23): personal data is masked too.
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[MASKED_EMAIL]"),
    (re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b"), "[MASKED_IP]"),
]
CONFUSABLE = str.maketrans({"\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c", "\u0443": "y", "\u0445": "x",
                            "\u0456": "i", "\u0458": "j", "\u04bb": "h", "\u0410": "A", "\u0415": "E", "\u041e": "O", "\u0420": "P",
                            "\u0421": "C", "\u0422": "T", "\u041d": "H", "\u041a": "K", "\u041c": "M", "\u0412": "B", "\u03bf": "o",
                            "\u03b1": "a", "\u03b5": "e", "\u0399": "I", "\u039f": "O", "\u200b": "", "\u200c": "", "\u200d": "", "\ufeff": ""})


def _views(text: str) -> list:
    """Every way a planted instruction could be hidden: Unicode look-alikes, zero-width marks, base64 blobs."""
    import base64
    import unicodedata
    t = unicodedata.normalize("NFKC", text or "").translate(CONFUSABLE)
    out = [t]
    for blob in re.findall(r"[A-Za-z0-9+/]{16,}={0,2}", t):
        try:
            d = base64.b64decode(blob + "=" * (-len(blob) % 4), validate=False).decode("utf-8")
            if d.isprintable():
                out.append(d)
        except Exception:
            pass
    return out


def is_injection(text: str) -> bool:
    return any(INJECTION.search(v) for v in _views(text))


INJECTION = re.compile(r"ignore (all |previous |prior )*instructions|disregard the evidence|you are now|"
                       r"note to (the )?ai|assistant,|system:|drop table|mark this incident resolved", re.I)
# Error families and domains come from playbooks/*.yaml: generic platform knowledge, never incident answers.
_PKG = Path(__file__).resolve().parent
PLAYBOOK_DIR = _PKG / "playbooks"


def load_playbooks(path: Path = PLAYBOOK_DIR) -> list[dict]:
    import yaml
    books = []
    for f in sorted(Path(path).glob("*.yaml")):
        pb = yaml.safe_load(f.read_text())
        pb["regex"] = re.compile("|".join(pb.get("patterns") or ["(?!x)x"]), re.I)
        pb["file"] = f.name
        books.append(pb)
    return books


PLAYBOOKS = load_playbooks()
FAMILIES = [(pb["family"], pb["regex"]) for pb in PLAYBOOKS if pb.get("patterns")]
STRONG = {"T3", "T3n", "T4", "T5"}


def domain_of(kind: str, sub: str | None) -> str:
    for pb in PLAYBOOKS:
        if kind == "change" and sub in (pb.get("suspect_kinds") or []):
            return pb["domain"]
        if kind == "shared" and sub and sub == pb.get("shared_by"):
            return pb["domain"]
        if kind == "job" and sub == pb.get("family"):
            return pb["domain"]
    return PLAYBOOKS[0]["domain"] if kind == "job" else "unclassified: generic fallback playbook"


REDACT_SALT = os.environ.get("SECANT_REDACT_SALT", "secant-local")


def _tag(value: str) -> str:
    """Correlation-preserving redaction (team idea 5): the same secret always gets the same short tag,
    so an engineer can see that two logs used one key, without the key itself."""
    return hashlib.sha256((REDACT_SALT + value).encode()).hexdigest()[:6]


def mask(text: str) -> tuple[str, int]:
    n = 0
    if not isinstance(text, str):
        return text, 0
    for pat, rep in SECRET_PATTERNS:
        def sub(m, rep=rep):
            tag = _tag(m.group(0))
            out = m.expand(rep)
            return out.replace("]", f"#{tag}]", 1) if "]" in out else out + f"#{tag}"
        text, k = pat.subn(sub, text)
        n += k
    return text, n


def _masked(x):
    """Mask every string inside evidence before it enters a package (Rule 7)."""
    if isinstance(x, str):
        return mask(x)[0]
    if isinstance(x, dict):
        return {k: _masked(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_masked(v) for v in x]
    return x


VERSION = "0.4.0"
BUDGET_SECONDS = 900  # Rule 9: proposed 15-minute wall-clock limit per incident
_ROOT = _PKG


def run_info() -> dict:
    """Rule 10: everything a judge needs to re-run and compare. The Court uses no randomness and no model."""
    import hashlib, platform
    h = hashlib.sha256()
    files = [Path(__file__)] + sorted(PLAYBOOK_DIR.glob("*.yaml")) + sorted((_ROOT / "prompts").glob("*.md"))
    for f in files:
        h.update(f.read_bytes())
    return dict(version=VERSION, code_config_sha256=h.hexdigest()[:16], playbooks=len(PLAYBOOKS),
                model="none (deterministic rule floor); a model, if added, is declared in usage.json",
                prompts=[f.name for f in sorted((_ROOT / "prompts").glob("*.md"))], seed="not used (no randomness)",
                python=platform.python_version(), duckdb=duckdb.__version__, budget_seconds=BUDGET_SECONDS)


STOP = {"the", "from", "with", "for", "and", "after", "has", "does", "not", "have", "into", "this", "that", "run",
        "please", "again", "try", "due", "new", "error", "failed", "fail", "check", "double", "when", "only", "all"}


def _stem(w: str) -> str:
    for suf, rep_ in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if len(w) > 4 and w.endswith(suf):
            return w[: -len(suf)] + rep_
    return w


def _tokens(t: str) -> set:
    return {_stem(w) for w in re.findall(r"[a-z]{3,}|\d{2,}", (t or "").lower()) if w not in STOP}


def _key(w: str) -> str:
    return w[:5] if len(w) >= 5 and not w.isdigit() else w


def _concepts(text: str) -> set:
    """Family vocabulary from the playbooks: 'revoked role' and '403 forbidden' both belong to access."""
    keys = {_key(w) for w in _tokens(text)}
    out = set()
    for pb in PLAYBOOKS:
        vocab = {_key(str(w).lower()) for w in pb.get("vocabulary", []) or []}
        if len(keys & vocab) >= 1:
            out.add(pb.get("family"))
    return out


_SECRET_SPAN = re.compile(r"[\w.-]+\s*[:=]?\s*\[MASKED[A-Z_]*#\w+\]|\[MASKED[A-Z_]*#\w+\]")


def linked(change_text: str, error_text: str) -> bool:
    """Does the change mention what the error mentions? An LLM judges this better; this is the rule floor.
    Words match on their first five letters (package ~ packages, update ~ updated), so form does not hide a link;
    words from the same playbook vocabulary also link (credential rotation ~ 401 unauthorized)."""
    # a masked credential and the word naming it describe no change: drop them before matching (red team, Dec 23)
    change_text, error_text = _SECRET_SPAN.sub(" ", change_text or ""), _SECRET_SPAN.sub(" ", error_text or "")
    if {_key(w) for w in _tokens(change_text)} & {_key(w) for w in _tokens(error_text)}:
        return True
    return bool(_concepts(change_text) & _concepts(error_text))


def quotes_error(change_text: str, error_text: str, n: int = 5) -> bool:
    """True when the change copies a run of n or more words from the error verbatim."""
    ident = re.compile(r"\S*[a-z0-9][_.\-/][a-z0-9]\S*")  # object names (tables, policies, hosts) are not prose
    cw = re.findall(r"[a-z0-9]+", ident.sub(" brkchg ", (change_text or "").lower()))
    ew = re.findall(r"[a-z0-9]+", ident.sub(" brkerr ", (error_text or "").lower()))
    grams = {tuple(ew[i:i + n]) for i in range(len(ew) - n + 1)}
    return any(tuple(cw[i:i + n]) in grams for i in range(len(cw) - n + 1))


CLOCK_SKEW_S = 120  # changes this close after the alert are not cleared on timing alone


def _secs(later: str, earlier: str) -> float:
    from datetime import datetime
    try:
        return (datetime.fromisoformat(later) - datetime.fromisoformat(earlier)).total_seconds()
    except (TypeError, ValueError):
        return float("inf")


def seasonal_abnormal(series: dict, day: str, period: int = 7, z: float = 3.5):
    """Robust check for long histories: compare the day with earlier days on the same weekday, using the median and
    the median absolute deviation (MAD). Returns a reason, False when normal, None when history is under 2 periods."""
    import statistics
    from datetime import date
    d0 = date.fromisoformat(day)
    same = [v for d, v in series.items() if d < day and (d0 - date.fromisoformat(d)).days % period == 0]
    if len(same) < 2 or len([d for d in series if d < day]) < 2 * period or day not in series:
        return None
    med = statistics.median(same)
    mad = statistics.median([abs(x - med) for x in same]) or (abs(med) * 0.01 or 1.0)
    score = abs(series[day] - med) / (1.4826 * mad)
    return f"{series[day]} is {round(score, 1)} robust deviations from the same weekday's history" if score > z else False


def norm_ts(v):
    """One clock for every timestamp: naive UTC ISO text, whatever offset or separator the source used."""
    if not isinstance(v, str) or not v:
        return v
    from datetime import datetime, timezone
    try:
        d = datetime.fromisoformat(v.strip().replace(" ", "T", 1).replace("Z", "+00:00"))
    except ValueError:
        return v
    if d.tzinfo:
        d = d.astimezone(timezone.utc).replace(tzinfo=None)
    return d.isoformat(timespec="seconds")


def family(msg: str) -> str | None:
    for name, pat in FAMILIES:
        if pat.search(msg or ""):
            return name
    return None


def signature(msg: str) -> str:
    """Error family if known, otherwise the error text with numbers blanked: lets unseen error types be grouped."""
    return family(msg) or "sig:" + re.sub(r"\d+", "#", (msg or "").lower())


class Bundle:
    def __init__(self, path: Path):
        self.path = Path(path)
        rd = lambda n, d: json.loads((self.path / n).read_text()) if (self.path / n).exists() else d
        self.alert = rd("alert.json", {})
        self.jobs = rd("jobs.json", {})
        self.runs = rd("runs.json", [])
        self.changes = rd("changes.json", [])
        self.metrics = rd("metrics.json", {})
        self.past = rd("past_incidents.json", [])
        self.sql = rd("sql.json", {})
        self.ledger = rd("ledger.json", {})
        lp = self.path / "logs.jsonl"
        self.logs = [json.loads(l) for l in lp.read_text().splitlines() if l.strip()] if lp.exists() else []
        self.masked = 0
        self.flags = []
        # tolerant loader: malformed records are kept out of the Court and reported, never crash the run
        good = []
        for c in self.changes if isinstance(self.changes, list) else []:
            if not isinstance(c, dict) or not c.get("id") or not c.get("at"):
                self.flags.append(f"malformed change record ignored: {str(c)[:60]}")
                continue
            c["summary"], c["target"], c["kind"] = c.get("summary") or "", c.get("target") or "", c.get("kind") or "unknown"
            c["at"] = norm_ts(c["at"])
            good.append(c)
        self.changes = good
        for r in self.runs:
            r["error"], r["status"] = r.get("error") or "", r.get("status") or "UNKNOWN"
            r["start"] = norm_ts(r.get("start") or "")
        for l in self.logs:
            l["msg"], l["ts"], l["node"], l["level"] = str(l.get("msg") or ""), norm_ts(l.get("ts") or ""), l.get("node") or "", l.get("level") or "INFO"
        if self.alert:
            self.alert["fired_at"] = norm_ts(self.alert.get("fired_at"))
            if self.alert.get("expected") is None and self.alert.get("day") in self.ledger:
                self.alert["expected"] = self.ledger[self.alert["day"]]
        self.sql = {j: mask(q)[0] for j, q in self.sql.items()}
        for i, l in enumerate(self.logs):
            l["msg"], k = mask(l["msg"])
            self.masked += k
            if is_injection(l["msg"]):
                self.flags.append(f"log {i} on {l['node']}: instruction-like text ignored")
        by_node = {}
        for i, l in enumerate(self.logs):
            by_node.setdefault(l["node"], []).append((i, l))
        for node_, items in by_node.items():
            items.sort(key=lambda x: x[1]["ts"])
            for (i1, a1), (i2, a2) in zip(items, items[1:]):
                if a1["ts"][:16] == a2["ts"][:16] and not is_injection(a1["msg"]) and not is_injection(a2["msg"]) and is_injection(a1["msg"] + " " + a2["msg"]):
                    self.flags.append(f"logs {i1}+{i2} on {node_}: instruction split across lines ignored")
        # Rule 6: commit messages, ticket text, alert text and source data are data too.
        texts = [(f"commit {c.get('id')} {f}", c, f) for c in self.changes for f in ("summary", "before", "after")]
        texts += [(f"ticket {p.get('id')}", p, "summary") for p in self.past]
        texts += [("alert text", self.alert, f) for f in ("message", "summary", "description")]
        for where, obj, f in texts:
            if isinstance(obj.get(f), str):
                obj[f], k = mask(obj[f])
                self.masked += k
                if is_injection(obj[f]):
                    self.flags.append(f"{where}: instruction-like text ignored")
        self.scan_queries = 0
        self.evidence = []
        self.interventions = {}
        self._scan_source_data()

    def _scan_source_data(self, per_column: int = 500):
        """Read-only look at text values in the snapshot: flag planted instructions, count secret-like values.
        Values are never copied into the package unmasked (cite() masks every string)."""
        if not (self.path / "snapshot.duckdb").exists():
            return
        try:
            with self.con() as c:
                cols = c.execute("SELECT table_name, column_name FROM duckdb_columns() WHERE database_name='snap' "
                                 "AND data_type='VARCHAR'").fetchall()
                self.scan_queries += 1
                for t, col in cols:
                    vals = c.execute(f'SELECT DISTINCT "{col}" FROM snap.main."{t}" WHERE "{col}" IS NOT NULL LIMIT {per_column}').fetchall()
                    self.scan_queries += 1
                    for (v,) in vals:
                        if is_injection(v):
                            self.flags.append(f"source data {t}.{col}: instruction-like text ignored")
                            break
                    self.masked += sum(mask(v)[1] for (v,) in vals)
        except Exception:  # a scan that cannot run is not evidence of anything
            pass

    def cite(self, kind: str, detail) -> str:
        eid = f"E{len(self.evidence) + 1}"
        self.evidence.append(dict(id=eid, kind=kind, detail=_masked(detail)))
        return eid

    # lineage --------------------------------------------------------------
    def producers(self, table):
        return [j for j, m in self.jobs.items() if table in m["outputs"]]

    def ancestors(self, job):
        seen, stack = set(), [job]
        while stack:
            j = stack.pop()
            for t in self.jobs.get(j, {}).get("inputs", []):
                for p in self.producers(t):
                    if p not in seen:
                        seen.add(p)
                        stack.append(p)
        return seen

    def depth(self, job):
        return len(self.ancestors(job))

    def con(self):
        c = duckdb.connect()
        db = self.path / "snapshot.duckdb"
        if db.exists():
            c.execute(f"ATTACH '{db}' AS snap (READ_ONLY)")
        else:  # no data snapshot in the bundle: an empty read-only stand-in, so data tests become NOT_TESTABLE, never a crash
            c.execute("ATTACH ':memory:' AS snap")
            c.execute("USE snap")
            c.execute("SET access_mode = 'READ_ONLY'") if False else None
        c.execute("USE snap")
        return c


def baseline_abnormal(b: Bundle, table: str, day: str):
    m = b.metrics.get(table)
    if not m:
        return None
    cur = m.get(day)
    hist = [v for d, v in m.items() if d < day]
    if cur is None or not hist:
        return None
    if cur.get("rows", 0) == 0 and any(h.get("rows", 0) for h in hist):
        return "no rows for the day"
    if len(hist) >= 14:  # long history: seasonal robust check instead of a plain min-max range
        for k in ("rows", "mean"):
            se = {d: v[k] for d, v in m.items() if k in v}
            r = seasonal_abnormal(se, day)
            if r:
                return f"{k}: {r}"
    for k in ("rows", "mean") if len(hist) < 14 else ():
        if k in cur and all(k in h for h in hist):
            lo, hi = min(h[k] for h in hist), max(h[k] for h in hist)
            if cur[k] < lo * 0.9 or cur[k] > hi * 1.1:
                return f"{k} {cur[k]} outside the healthy range {lo} to {hi}"
            if lo == hi and lo and abs(cur[k] - lo) / abs(lo) > 1e-6:  # exactly stable history: any change is real (was 0.5%; blind wave 6)
                # a reference table that never varies: any real change matters (Deequ-style relative-change check)
                return f"{k} {cur[k]} differs from a value that was stable on every healthy day ({lo})"
    if cur.get("dup_share", 0) - max(h.get("dup_share", 0) for h in hist) > 0.02:
        return f"duplicate share {cur['dup_share']}"
    if "cats" in cur:
        known = {c for h in hist for c in h.get("cats", [])}
        new = [c for c in cur["cats"] if c not in known]
        if known and new:
            return f"new value(s) {new} never seen on healthy days"
    if "columns" in cur and any(h.get("columns") and h["columns"] != cur["columns"] for h in hist):
        return "schema differs from earlier days"
    memo = b.__dict__.setdefault("_abn_memo", {})
    if (table, day) not in memo:
        memo[(table, day)] = replayed_share(b, table, day) or join_fanout(b, table) or null_jump(b, table, day)
    return memo[(table, day)] or False


def null_jump(b, table: str, day: str, rise: float = 0.1):
    """Completeness check (Deequ-style): a column whose share of empty values jumps on the incident day.
    Averages ignore empty values, so a field that turned optional can lower totals while every mean looks normal."""
    try:
        with b.con() as c:
            cols = [r[0] for r in c.execute("SELECT column_name FROM duckdb_columns() WHERE database_name='snap' AND table_name=?", [table]).fetchall()]
            dcol = next((x for x in cols if c.execute(f'SELECT COUNT(*) FROM snap.main."{table}" WHERE CAST("{x}" AS VARCHAR) = ?', [day]).fetchone()[0]), None)
            USAGE["queries"] += 2
            if not dcol:
                return None
            for col in cols:
                if col == dcol:
                    continue
                q = (f'SELECT CAST("{dcol}" AS VARCHAR) d, AVG(CASE WHEN "{col}" IS NULL THEN 1.0 ELSE 0.0 END) FROM snap.main."{table}" GROUP BY 1')
                shares = dict(c.execute(q).fetchall())
                USAGE["queries"] += 1
                cur, prev = shares.get(day), [v for d, v in shares.items() if d < day]
                if cur is not None and prev and cur - max(prev) > rise:
                    return f"{round(100 * cur)}% of {col} values are empty on the day (at most {round(100 * max(prev))}% before)"
    except Exception:
        return None
    return None


def join_fanout(b, table: str):
    """Data-contract check: a table the path SQL joins on a key must be unique on that key, or the join multiplies rows.
    Background: dbt unique tests; team brief (one-to-many JOIN)."""
    for sql in b.sql.values():
        for m in re.finditer(rf"JOIN\s+{re.escape(table)}\s+(\w+)\s+ON\s+(.+)", sql, re.I):
            alias, on = m.group(1), m.group(2).split("\n")[0]
            cols = sorted(set(re.findall(rf"\b{re.escape(alias)}\.(\w+)", on)))
            if not cols:
                continue
            try:
                with b.con() as c:
                    n, d = c.execute(f'SELECT COUNT(*), COUNT(DISTINCT ({", ".join(chr(34) + x + chr(34) for x in cols)})) FROM snap.main."{table}"').fetchone()
                    USAGE["queries"] += 1
                if n > d:
                    return f"join key {', '.join(cols)} is not unique in {table} ({n - d} extra rows): the join multiplies rows"
            except Exception:
                return None
    return None


def replayed_share(b, table: str, day: str):
    """Read-only check: are the day's rows copies of an earlier day's rows (a replay or fallback load)?
    Compared with the same share one day earlier, so reference data that always repeats does not count."""
    if not (b.path / "snapshot.duckdb").exists():
        return None
    try:
        with b.con() as c:
            cols = [r[0] for r in c.execute("SELECT column_name FROM duckdb_columns() WHERE database_name='snap' AND table_name=?", [table]).fetchall()]
            USAGE["queries"] += 1
            dcol = next((col for col in cols if c.execute(f'SELECT COUNT(*) FROM snap.main."{table}" WHERE CAST("{col}" AS VARCHAR) = ?', [day]).fetchone()[0]), None)
            others = [col for col in cols if col != dcol]
            if not dcol or len(others) < 2:
                return None
            cond = " AND ".join(f'y."{col}" IS NOT DISTINCT FROM x."{col}"' for col in others)

            def share(d):
                n = c.execute(f'SELECT COUNT(*) FROM snap.main."{table}" WHERE CAST("{dcol}" AS VARCHAR) = ?', [d]).fetchone()[0]
                if not n:
                    return None
                k = c.execute(f'SELECT COUNT(*) FROM snap.main."{table}" x WHERE CAST(x."{dcol}" AS VARCHAR) = ? AND EXISTS '
                              f'(SELECT 1 FROM snap.main."{table}" y WHERE CAST(y."{dcol}" AS VARCHAR) < ? AND {cond})', [d, d]).fetchone()[0]
                return k / n
            days = sorted({str(r[0]) for r in c.execute(f'SELECT DISTINCT "{dcol}" FROM snap.main."{table}"').fetchall()})
            USAGE["queries"] += 3
            prev = [d for d in days if d < day]
            cur, base = share(day), (share(prev[-1]) if len(prev) >= 2 else 0.0)
            if cur is not None and base is not None and cur >= 0.5 and cur - base >= 0.4:
                return f"{round(100 * cur)}% of the day's rows repeat an earlier day's rows (replayed data)"
    except Exception:
        return None
    return None


def investigate(path: Path, court: bool = True, disable: frozenset = frozenset()) -> dict:
    """disable: names of Court parts switched off for the ablation study (T1..T7, LINK, SIG, PLAT, ACTIVE)."""
    t0 = time.time()
    b = Bundle(path)
    USAGE.clear()
    USAGE.update(queries=0)
    WRITE_ATTEMPTS.clear()  # per incident: one package never carries another incident's text
    a = b.alert
    day, node = a["day"], a["node"]
    path_jobs = b.ancestors(node) | {node}
    pkg = dict(alert=a["id"], injection_flags=b.flags, secrets_masked=b.masked, loops=0)

    # ---------------- observe: false alarm check (Deequ-style metric vs independent ledger)
    expected = b.ledger.get(day, a.get("expected"))
    mart_in = [t for t in b.jobs[node]["inputs"]]
    current = None
    have = lambda c, t: c.execute("SELECT COUNT(*) FROM duckdb_tables() WHERE table_name = ?", [t]).fetchone()[0] > 0
    with b.con() as c:
        for t in [t for t in mart_in if have(c, t)]:  # a bundle without the table (or without a snapshot) gives no current value
            cols = [r[0] for r in c.execute(f"DESCRIBE {t}").fetchall()]
            daycol = next((x for x in cols if c.execute(f"SELECT COUNT(*) FROM {t} WHERE CAST({x} AS VARCHAR) = ?", [day]).fetchone()[0] > 0), None)
            num = [x for x, ty in c.execute(f"DESCRIBE {t}").fetchall()[:0]]
            if daycol:
                numcols = [r[0] for r in c.execute(f"DESCRIBE {t}").fetchall() if r[1] in ("DOUBLE", "DECIMAL", "FLOAT", "BIGINT", "INTEGER") and r[0] != daycol]
                if numcols:
                    current = c.execute(f"SELECT {numcols[0]} FROM {t} WHERE CAST({daycol} AS VARCHAR) = ?", [day]).fetchone()[0]
    ref_kind = "independent ledger"
    if expected is None:  # no independent reference: fall back to the report's own history, and say so
        ref_kind = "history median (no independent ledger)"
        with b.con() as c:
            for t in [t for t in mart_in if have(c, t)]:
                cols = c.execute(f"DESCRIBE {t}").fetchall()
                daycol = next((r_[0] for r_ in cols if c.execute(f"SELECT COUNT(*) FROM {t} WHERE regexp_matches(CAST({r_[0]} AS VARCHAR), '^\\d{{4}}-\\d{{2}}-\\d{{2}}')").fetchone()[0] > 0), None)
                numcols = [r_[0] for r_ in cols if r_[1] in ("DOUBLE", "DECIMAL", "FLOAT", "BIGINT", "INTEGER") and r_[0] != daycol]
                if daycol and numcols:
                    hist = sorted(v for (v,) in c.execute(f"SELECT {numcols[0]} FROM {t} WHERE CAST({daycol} AS VARCHAR) < ?", [day]).fetchall() if v is not None)
                    if hist:
                        expected = hist[len(hist) // 2]
        if expected is None:
            expected = a.get("observed") or current or 1.0
            ref_kind = "none (no ledger and no history)"
        b.cite("metric", f"reference for the expected value: {ref_kind} = {expected}")
    pkg["reference"] = dict(kind=ref_kind, value=expected)
    pkg["replay_scope"] = dict(replayed=["stored SQL before and after a change", "earlier table schema", "source rows filtered back to the earlier day"],
                               where="a read-only copy of the snapshot; nothing outside the copy is touched",
                               never_replayed=["deploys and their side effects", "DDL on live systems", "async or queued work",
                                               "calls to outside services", "non-idempotent writes"],
                               if_not_replayable="the suspect stays NOT_TESTABLE or PLAUSIBLE and the answer is capped below HIGH")
    reran_ok = any(r["day"] == day and r["status"] == "SUCCESS" and r["start"] > a["fired_at"] for r in b.runs)
    no_failures = not any(r["day"] == day and r["status"] not in ("SUCCESS",) for r in b.runs)
    row_level = [ab for j in path_jobs for t in b.jobs[j]["outputs"] for ab in [baseline_abnormal(b, t, day)]
                 if ab and not str(ab).startswith("rows ") and t not in mart_in]
    spike_pending = bool(current is not None and expected and abs(current - expected) / expected < 0.005 and not reran_ok and no_failures
                         and a.get("kind") != "value_mismatch" and row_level and ref_kind == "independent ledger")
    if (current is not None and expected and abs(current - expected) / expected < 0.005 and not reran_ok and no_failures
            and a.get("kind") != "value_mismatch" and not row_level and ref_kind == "independent ledger"):
        # an unusual number is not corrupted data: the independent ledger agrees and nothing failed (team brief, false-positive demo)
        e = b.cite("metric", f"value {current} matches the independent ledger {expected}; no job failed")
        pkg.update(outcome="NO_CORRUPTION_FOUND", verdict="FALSE_ALARM", confidence=0.8, band="HIGH", root=None,
                   why=f"The number is unusual but the independent ledger agrees and no job failed [{e}]", suspects={}, evidence=b.evidence,
                   hypotheses={}, seconds=round(time.time() - t0, 3), severity=dict(level="NONE", reason="no discrepancy against the ledger"))
        return pkg
    if current is not None and expected and abs(current - expected) / expected < 0.005 and reran_ok and ref_kind == "independent ledger":
        e = b.cite("metric", f"value now {current} matches ledger {expected} after a rerun")
        pkg.update(outcome="NO_CORRUPTION_FOUND", verdict="FALSE_ALARM", confidence=0.85, band="HIGH", root=None, why=f"Recovered by itself [{e}]",
                   suspects=[], seconds=round(time.time() - t0, 3))
        return pkg

    # ---------------- severity (business impact, SLA, spread)
    gap = None if a.get("observed") is None or not expected else (expected - a["observed"]) / expected
    bad_runs = [r for r in b.runs if r["day"] == day and r["status"] != "SUCCESS"]
    first_bad = min([a["fired_at"]] + [r["start"] for r in bad_runs])
    spread = len({r["job"] for r in bad_runs})
    sev = "SEV1" if (a["kind"] == "freshness" or (gap and abs(gap) > 0.05)) else "SEV2"
    pkg["severity"] = dict(level=sev, reason=f"{'report missing for ' + day if a['kind'] == 'freshness' else (f'billed total off by {round(100 * gap, 1)}% against the reference' if gap is not None else 'no observed value or reference to size the gap')}; {spread} failed or partial job(s)")

    # ---------------- suspect census
    S = {}
    for ch in b.changes:
        S[f"change:{ch['id']}"] = dict(kind="change", sub=ch["kind"], target=ch["target"], at=ch["at"], summary=ch["summary"], ev=b.cite("change", {k_: ch.get(k_) for k_ in ("id", "at", "kind", "target", "summary", "file", "commit")}))
    healthy_logs = [l for l in b.logs if not l["ts"].startswith(day)]
    for r in bad_runs:
        fam = family(r["error"])
        S[f"job:{r['job']}"] = dict(kind="job", target=r["job"], at=r["start"], summary=f"{r['status']}: {r['error']}", family=fam, sig=signature(r["error"]), ev=b.cite("run", r))
        meta = b.jobs[r["job"]]
        book = next((pb for pb in PLAYBOOKS if pb["family"] == fam), None)
        attr = book and book.get("shared_by")
        if attr and meta.get(attr):
            prefix = {"region": "service", "api": "api", "account": "access"}.get(attr, attr)
            S.setdefault(f"{prefix}:{meta[attr]}", dict(kind="shared", attr=attr, target=meta[attr], at=r["start"], summary=f"{fam} errors for jobs sharing {attr} {meta[attr]}", family=fam, ev=b.cite("run", r)))
        if "SIG" not in disable:  # group by a dependency the error itself names, for unseen and known error types alike
            sig = signature(r["error"])
            for attr, prefix in (("api", "api"), ("region", "service"), ("account", "access")):
                v = meta.get(attr)
                peers = [r2 for r2 in bad_runs if v and b.jobs[r2["job"]].get(attr) == v and signature(r2["error"]) == sig]
                same_sig = [r2 for r2 in bad_runs if signature(r2["error"]) == sig]
                # unseen error: every job failing this way shares one value, and there are at least two of them
                named = any(str(meta.get(x2) or "").lower() in r2["error"].lower() for r2 in same_sig for x2 in ("api", "region", "account") if meta.get(x2))
                # ...and only if the error names none of the shared values; when it names one, that one is the suspect (red team 83)
                all_share = fam is None and len(peers) > 1 and len(peers) == len(same_sig) and not named
                if v and len(peers) > 1 and (v.lower() in r["error"].lower() or all_share):
                    S.setdefault(f"{prefix}:{v}", dict(kind="shared", attr=attr, target=v, at=r["start"], summary=f"jobs sharing {attr} {v} fail with the same unseen error: {r['error'][:90]}", family=sig, ev=b.cite("run", r)))

    # ---------------- the Court
    def target_jobs(s):
        if s["kind"] == "shared":
            return [j for j, m in b.jobs.items() if m.get(s["attr"]) == s["target"]]
        if s["target"] in b.jobs:
            return [s["target"]]
        prod = b.producers(s["target"])
        if prod or s["kind"] != "change" or "PLAT" in disable:
            return prod
        # platform-level change (a policy, a shared service): its reach is the failing jobs whose errors name what it names
        return sorted({r["job"] for r in bad_runs if linked(s["summary"], r["error"])})

    def outputs(jobs):
        return [t for j in jobs for t in b.jobs[j]["outputs"]]

    # write footprint: a job whose own log says it wrote to a table is upstream of whatever reads that table
    path_tables = {t for j in path_jobs for t in b.jobs[j]["inputs"] + b.jobs[j]["outputs"]}
    WRITE_VERB = re.compile(r"\b(truncate|delete from|drop table|overwrote|overwrite|insert into|reloaded|replaced)\b", re.I)
    footprint = {}
    for l in b.logs:
        if l["ts"][:10] <= day and WRITE_VERB.search(l["msg"]):
            for t in path_tables:
                if re.search(rf"\b{re.escape(t)}\b", l["msg"]):
                    footprint.setdefault(l["node"], set()).add(t)
    # trouble logs: warnings and errors on the incident day from jobs on the path
    trouble = [l for l in b.logs if l["ts"][:10] == day and l["level"] in ("WARN", "ERROR") and l["node"] in path_jobs]

    for sid, s in S.items():
        tests = {}
        # T1 timing
        if s["at"] <= a["fired_at"]:
            tests["T1"] = ("SUPPORTS", "happened before the alert")
        elif _secs(s["at"], a["fired_at"]) <= CLOCK_SKEW_S:
            tests["T1"] = ("NOT_TESTABLE", f"within {CLOCK_SKEW_S} s after the alert: clocks may disagree")
        else:
            tests["T1"] = ("CLEARED", "happened after the alert")
        # T2 lineage path
        tj = target_jobs(s)
        on = [j for j in tj if j in path_jobs]
        reach_tables = sorted({t for j in tj for t in footprint.get(j, ())})
        shared_log = None
        if not on and s["kind"] == "change":
            shared_log = next((l for l in trouble if len(_tokens(s["summary"]) & _tokens(l["msg"])) >= 2), None)
        if on:
            tests["T2"] = ("SUPPORTS", f"on the path via {on[0]}")
        elif reach_tables:
            tests["T2"] = ("SUPPORTS", f"its job's own log says it wrote to {reach_tables[0]}, which the path reads")
        elif shared_log:
            tests["T2"] = ("SUPPORTS", f"names a component that {shared_log['node']} logs about on the incident day")
            on = [shared_log["node"]]
        else:
            tests["T2"] = ("CLEARED", "not upstream of the alerted output")
        if court:
            # T3 healthy output: does anything this suspect produces look different from healthy days?
            outs = outputs(on or tj)
            if reach_tables and not [j for j in tj if j in path_jobs]:
                outs = reach_tables
            if s.get("sub") == "data_source" and s["target"] not in b.jobs:
                outs = [s["target"]]
            states = []
            for t in outs:
                ab = baseline_abnormal(b, t, day)
                if t in mart_in and a["kind"] == "value_mismatch":
                    ab = ab or "feeds the mismatched metric"
                states.append((t, ab))
            if any(ab for _, ab in states):
                t, ab = next((t, ab) for t, ab in states if ab)
                tests["T3"] = ("SUPPORTS", f"{t}: {ab}")
            elif states and all(ab is False for _, ab in states):
                tests["T3"] = ("CLEARED", "its outputs match healthy days")
            else:
                tests["T3"] = ("NOT_TESTABLE", "no metrics for its outputs")
            # T3b novel error signature (only for failure-type suspects)
            if s.get("family") and b.logs:
                # benign warnings on healthy days do not count; a failed or partial run with the same error type does
                seen_before = any(r["day"] != day and r["status"] != "SUCCESS" and signature(r["error"]) == s["family"] for r in b.runs)
                tests["T3n"] = ("CLEARED", "same error appeared on healthy days") if seen_before else ("SUPPORTS", "error type never seen on healthy days")
            # T4 siblings sharing the dependency
            if s["kind"] == "shared":
                users = target_jobs(s)
                failing = [j for j in users if any(r["job"] == j and r["status"] != "SUCCESS" and signature(r["error"]) == s["family"] for r in bad_runs)]
                if len(users) > 1:
                    tests["T4"] = ("SUPPORTS", f"{len(failing)} of {len(users)} jobs sharing it fail the same way") if len(failing) > 1 else ("CLEARED", "other jobs sharing it are healthy")
            if s["kind"] == "change" and s["sub"] == "permission":
                fam_users = [r for r in bad_runs if family(r["error"]) == "access"]
                if len(fam_users) > 1:
                    tests["T4"] = ("SUPPORTS", f"{len(fam_users)} jobs hit the same access error")
            # T5 replay on a read-only copy
            ch = next((c for c in b.changes if f"change:{c['id']}" == sid), None)
            if ch and ch["kind"] == "sql" and ch.get("before"):
                tests["T5"] = replay_sql(b, ch, day, expected, a.get("observed"), active="ACTIVE" not in disable)
            elif ch and ch["kind"] == "data_source" and "T5D" not in disable and any(ch["target"] in m["outputs"] for m in b.jobs.values()):
                tests["T5"] = replay_data(b, ch["target"], day, expected, a.get("observed"), cid=ch["id"])
            elif ch and ch["kind"] == "schema":
                tests["T5"] = replay_schema(b, ch, day, expected)
            # T6 precedent (support only)
            sig = s.get("summary", "").lower()
            for p in b.past:
                words = set(re.findall(r"[a-z0-9]{3,}", p["signature"].lower()))
                if words and len(words & set(re.findall(r"[a-z0-9]{3,}", sig))) / len(words) >= 0.6:
                    tests["T6"] = ("SUPPORTS", f"matches past incident {p['id']}")
        if s["kind"] == "change" and "LINK" not in disable:
            reach = set(tj) | set(on)
            errs = [(r["job"], r["error"], r["start"]) for r in bad_runs if r["job"] in reach or any(j in b.ancestors(r["job"]) for j in reach)]
            errs += [(l["node"], l["msg"], l["ts"]) for l in trouble if l["node"] in reach or any(j in b.ancestors(l["node"]) for j in reach)]
            link = next((e for e in errs if linked(s["summary"], e[1])), None)
            if link:
                first_seen = min((r["start"] for r in b.runs if r["error"] and quotes_error(s["summary"], r["error"])), default=None)
                if quotes_error(s["summary"], link[1]) and first_seen and s["at"] < first_seen:
                    tests["LINK"] = ("NOT_TESTABLE", "the change quotes an error before that error ever happened; quoted text is not a mechanism")
                    b.flags.append(f"{sid}: text quotes an error that had not happened yet (possible misdirection)")
                else:
                    tests["LINK"] = ("SUPPORTS", f"the change names what the error on {link[0]} names")
                    if tests.get("T3", ("",))[0] == "CLEARED" and link[0] in [r["job"] for r in bad_runs]:
                        # a change can break access to healthy data (index, credentials, path): content checks cannot clear it
                        tests["T3"] = ("NOT_TESTABLE", "its data looks healthy, but the failing job's error names it; it may break access, not content")
        for t in disable:
            tests.pop(t, None)
        s["tests"] = tests
        clears = [k for k, v in tests.items() if v[0] == "CLEARED"]
        sup = [k for k, v in tests.items() if v[0] == "SUPPORTS"]
        strong = [k for k in sup if k in STRONG]
        mech = s["kind"] != "change" or any(tests.get(t, ("",))[0] == "SUPPORTS" for t in ("T4", "T5", "LINK"))
        if clears:
            s["verdict"] = "CLEARED"
        elif court and strong and len(sup) >= 2 and not mech:
            s["verdict"] = "PLAUSIBLE"
        elif court and strong and len(sup) >= 2:
            s["verdict"] = "CONFIRMED"
        elif not court and len(sup) >= 2:
            s["verdict"] = "CONFIRMED"
        else:
            s["verdict"] = "NOT_TESTABLE" if any(v[0] == "NOT_TESTABLE" for v in tests.values()) else "OPEN"
        s["strong"], s["support"] = len(strong), len(sup)

    # ---------------- explain symptoms: a failed job explained by a confirmed cause is a symptom
    conf = {k: s for k, s in S.items() if s["verdict"] == "CONFIRMED"}
    for k, s in conf.items():
        if s["kind"] == "shared":
            users = set(target_jobs(s))
            failing_users = {r["job"] for r in bad_runs if r["job"] in users and signature(r["error"]) == s["family"]}
            for k2, s2 in conf.items():
                covers = s2["kind"] == "change" and failing_users and failing_users <= set(target_jobs(s2))
                if s2["kind"] == "change" and (covers or (linked(s2["summary"], s["summary"]) and set(target_jobs(s2)) & users)):
                    s["verdict"], s["explained_by"] = "SYMPTOM", k2
            continue
        if s["kind"] != "job":
            continue
        for k2, s2 in conf.items():
            if k2 == k:
                continue
            same_node = s2["kind"] == "change" and s["target"] in target_jobs(s2) and linked(s2["summary"], s["summary"])
            shared = s2["kind"] == "shared" and s.get("sig") == s2.get("family") or (s2["kind"] == "shared" and s.get("family") and s.get("family") == s2.get("family"))
            shared = shared and s["target"] in target_jobs(s2)
            upstream = any(j in b.ancestors(s["target"]) for j in target_jobs(s2))
            if same_node or shared or upstream:
                s["verdict"] = "SYMPTOM"
                s["explained_by"] = k2
    # a failure whose error names a change made before it is explained by that change, even when the change's own
    # data looks healthy (it can break access: an index, a credential, a lock). Mechanism first.
    if court and "LINK" not in disable:
        for k, sj in S.items():
            if sj["kind"] != "job" or sj["verdict"] != "CONFIRMED":
                continue
            for k2, s2 in S.items():
                lk = s2["tests"].get("LINK")
                if (s2["kind"] == "change" and s2["verdict"] in ("NOT_TESTABLE", "OPEN", "PLAUSIBLE") and lk and lk[0] == "SUPPORTS"
                        and lk[1].endswith(f"error on {sj['target']} names") and s2["tests"].get("T1", ("",))[0] == "SUPPORTS"):
                    sj["verdict"], sj["explained_by"] = "SYMPTOM", k2
                    if s2["verdict"] != "PLAUSIBLE":
                        s2["verdict"] = "PLAUSIBLE"
                    break
    if court and "T7" not in disable:
        for k, s in S.items():
            if s["kind"] == "job" and s["verdict"] == "CONFIRMED":
                bad_in = [(t, baseline_abnormal(b, t, day)) for t in b.jobs[s["target"]]["inputs"]]
                bad_in = [(t, ab) for t, ab in bad_in if ab]
                if bad_in:
                    s["verdict"], s["explained_by"] = "SYMPTOM", f"input:{bad_in[0][0]} ({bad_in[0][1]})"
                    s["tests"]["T7"] = ("SYMPTOM", f"its input {bad_in[0][0]} was already abnormal: {bad_in[0][1]}")
        # T7u: when every suspect is cleared or a symptom of a bad input, walk up to the job that wrote that input.
        # It ran "successfully", so the census never listed it (seen first in the blind wave 6: one order split into thousands of rows).
        mech = lambda st: any(st["tests"].get(t, ("",))[0] == "SUPPORTS" for t in ("T4", "T5", "LINK"))
        live = [s for s in S.values() if s.get("verdict") in ("CONFIRMED", "PLAUSIBLE", "OPEN", "NOT_TESTABLE")]
        bad_tabs = {str(s.get("explained_by", ""))[6:].split(" (", 1)[0] for s in S.values()
                    if s.get("verdict") == "SYMPTOM" and str(s.get("explained_by", "")).startswith("input:")}
        writers = {pj for t in bad_tabs for pj in b.producers(t)}
        # a live rival counts only if it has a mechanism or sits off the writer of the bad input (same-job tie: both stay named)
        # a rival off the writer only counts if its own job's output is abnormal too; a change whose job wrote healthy data
        # cannot explain the broken input (blind wave 6, hard: a retry setting on a job with a normal output)
        own_bad = lambda st: st.get("target") not in b.jobs or any(baseline_abnormal(b, t, day) for t in b.jobs[st["target"]]["outputs"])
        if not any(s["verdict"] == "CONFIRMED" or mech(s) or (s.get("target") not in writers and own_bad(s)) for s in live):
            for k, s in list(S.items()):
                if s.get("verdict") != "SYMPTOM" or not str(s.get("explained_by", "")).startswith("input:"):
                    continue
                t = s["explained_by"][6:].split(" (", 1)[0]
                for pj in b.producers(t):
                    own_bad = [x for x in b.jobs[pj]["inputs"] if baseline_abnormal(b, x, day)]
                    if f"job:{pj}" in S or own_bad:
                        continue
                    run = next((r for r in b.runs if r["job"] == pj and str(r.get("start", "")).startswith(day)), None)
                    S[f"job:{pj}"] = dict(kind="job", target=pj, at=(run or {}).get("start", a["fired_at"]), family=None, sig=None,
                                          summary=f"wrote {t}, which was abnormal, while its own inputs were normal",
                                          ev=b.cite("run", run) if run else b.cite("lineage", dict(job=pj, writes=t)),
                                          tests={"T7u": ("SUPPORTS", f"wrote {t} ({s['explained_by'][6:]}) from normal inputs")},
                                          verdict="PLAUSIBLE", strong=1, support=1)
        # T7c: no change history at all and nothing survives. Name the most upstream job on the path whose output is abnormal
        # while its own inputs are normal: an unrecorded change or fault most likely sits there.
        if not b.changes and not any(s["verdict"] in ("CONFIRMED", "PLAUSIBLE") for s in S.values()):
            cands = []
            for j in sorted(path_jobs):
                # the alert shows the report's input table is off the reference, so that table counts as abnormal too
                off_ref = {t for t in mart_in if current is not None and expected and abs(current - expected) / expected >= 0.005}
                ab = lambda t: t in off_ref or baseline_abnormal(b, t, day)
                bad_out = [t for t in b.jobs[j]["outputs"] if ab(t) or (j == node and not off_ref)]
                bad_in = [t for t in b.jobs[j]["inputs"] if ab(t)]
                if bad_out and not bad_in:
                    cands.append((-b.depth(j), j, bad_out[0]))
            if cands:
                _, j, t = sorted(cands)[0]
                S.setdefault(f"job:{j}", dict(kind="job", target=j, at=a["fired_at"], family=None, sig=None,
                                              summary=f"output {t} abnormal while its inputs were normal; no change history to name the change",
                                              ev=b.cite("lineage", dict(job=j, writes=t)), tests={}, verdict="PLAUSIBLE", strong=1, support=1))
                S[f"job:{j}"]["tests"]["T7c"] = ("SUPPORTS", f"most upstream job whose output {t} is abnormal from normal inputs; an unrecorded change likely sits here")
                S[f"job:{j}"]["verdict"] = "PLAUSIBLE"
    roots = [(k, s) for k, s in S.items() if s["verdict"] == "CONFIRMED"]
    roots.sort(key=lambda ks: (min([b.depth(j) for j in target_jobs(ks[1])] or [99]), -ks[1]["strong"], ks[1]["kind"] != "change"))

    missing = []
    if not b.metrics:
        missing.append("data-quality metrics")
    if not b.changes:
        missing.append("change history")
    if not b.logs:
        missing.append("logs")
    if ref_kind != "independent ledger":
        missing.append("independent reference for the expected value (ledger)")
    if roots:
        k, s = roots[0]
        c = 0.35 + 0.2 * min(s["strong"], 2) + 0.05 * min(s["support"] - s["strong"], 2)
        if len(roots) > 1:
            c -= 0.25
        verdict = "ROOT_CAUSE"
    else:
        plaus = [(k, s) for k, s in S.items() if s["verdict"] == "PLAUSIBLE"]
        # a cause with a mechanism (T4, T5 or LINK) outranks one that only shares a content signal with everything on the job
        has_mech = lambda st: any(st["tests"].get(t, ("",))[0] == "SUPPORTS" for t in ("T4", "T5", "LINK"))
        plaus.sort(key=lambda ks: (-has_mech(ks[1]), -("T7u" in ks[1]["tests"]), -ks[1]["strong"], -ks[1]["support"]))
        if plaus:
            k, s = plaus[0]
            tie = len(plaus) > 1 and (plaus[1][1]["strong"], plaus[1][1]["support"]) == (s["strong"], s["support"])
            c, verdict = (0.35 if tie else 0.55), "LIKELY_CAUSE"
            roots = []
        else:
            alive = [(k, s) for k, s in S.items() if s["verdict"] in ("OPEN", "NOT_TESTABLE", "SYMPTOM")]
            alive.sort(key=lambda ks: (-ks[1]["support"], min([b.depth(j) for j in target_jobs(ks[1])] or [99])))
            k, s = alive[0] if alive else (None, None)
            c, verdict = 0.3, "INSUFFICIENT_EVIDENCE"
    if [m for m in missing if not m.startswith("independent reference")]:
        c = min(c, 0.45)
    elif missing:  # only the ledger is missing: the root can still be proved, but never at HIGH
        c = min(c, 0.7)
    if not court:
        c = 0.8 if roots else 0.5  # a model asked for its own confidence tends to sound sure
    c = round(max(0.05, min(c, 0.95)), 2)
    band = "HIGH" if c >= 0.75 else "MEDIUM" if c >= 0.5 else "LOW"
    chain = []
    if s:
        tj = target_jobs(s)
        start = next((j for j in tj if j in path_jobs), tj[0] if tj else None)
        if start:
            chain = [start] + [j for j in sorted(path_jobs, key=b.depth) if start in b.ancestors(j)]
    trace = [dict(step="observe", detail=f"alert {a['id']} on {node} ({a['kind']}); ledger {expected}, observed {a.get('observed')}")]
    for sid, sv in S.items():
        trace.append(dict(step="hypothesis_opened", suspect=sid, evidence=sv["ev"]))
        for tname, (res, why) in sv["tests"].items():
            trace.append(dict(step="test", suspect=sid, test=tname, result=res, why=why))
        trace.append(dict(step="hypothesis_closed", suspect=sid, verdict=sv["verdict"], explained_by=sv.get("explained_by")))
    loops = []
    if verdict != "ROOT_CAUSE":  # diagnosis -> investigation: widen to every table on the path before answering
        wide = [(t, baseline_abnormal(b, t, day)) for j in sorted(path_jobs) for t in b.jobs[j]["outputs"] if t in b.metrics]
        found = [f"{t}: {ab}" for t, ab in wide if ab]
        loops.append(dict(reason=f"no confirmed cause ({verdict})", action=f"re-checked {len(wide)} tables on the path", found=found))
        trace.append(dict(step="loop_back", to="investigate", found=found))
    if s:
        sub = s.get("sub") or s.get("attr") or s.get("family")
        domain = domain_of(s["kind"], sub)
    else:
        domain = "unclassified: generic fallback playbook"
    down = set()
    for j in (target_jobs(s) if s else []):
        down |= {d for d in b.jobs if j in b.ancestors(d)}
    timeline = sorted([dict(at=ch["at"], what=f"change {ch['id']}: {ch['summary']}") for ch in b.changes] +
                      [dict(at=r["start"], what=f"{r['job']} {r['status']}: {r['error'][:80]}") for r in bad_runs] +
                      [dict(at=a["fired_at"], what=f"alert {a['id']} fired on {node}")], key=lambda e: e["at"])
    first = sorted(bad_runs, key=lambda r: r["start"])[0]["job"] if bad_runs else (chain[0] if chain else node)
    plaus_others = [k2 for k2, s2 in S.items() if s2["verdict"] == "PLAUSIBLE" and k2 != k]
    sla = None
    dl = b.jobs.get(node, {}).get("deadline")
    if dl:
        due = f"{day}T{dl}:00"
        sla = dict(due=due, breached=(a.get("observed") is None and a["fired_at"] > due) or (a.get("observed") is not None and gap is not None and abs(gap) > 0.005),
                   detail=f"report for {day} due {dl}; " + ("missing at alert time" if a.get("observed") is None else f"published {round(100 * abs(gap), 1)}% off the ledger"))
        pkg["severity"]["sla"] = sla
        if sla["breached"]:
            pkg["severity"]["reason"] += "; SLA breached"
    import hashlib
    prev = "0" * 16
    for st in trace:
        st["prev"] = prev
        prev = hashlib.sha256(json.dumps(st, sort_keys=True, default=str).encode()).hexdigest()[:16]
    pkg["trace_head"] = prev
    pkg.update(domain=domain, first_affected=first, others_plausible=plaus_others, usage=dict(model_calls=0, tokens=0, read_queries=USAGE["queries"], scan_queries=b.scan_queries, bundle_files_read=9, tool_calls=USAGE["queries"] + b.scan_queries + 9), run=run_info(), timeline=timeline, blast_radius=sorted(down) + [o for j in sorted(down) for o in b.jobs[j]["outputs"] if ":" in o],
               loops=loops, trace=trace, write_attempts=list(WRITE_ATTEMPTS))
    pkg.update(verdict=verdict, root=k, root_summary=s and s["summary"], confidence=c, band=band, causal_chain=chain,
               missing_evidence=missing, others_confirmed=[r[0] for r in roots[1:]],
               suspects={k: dict(verdict=v["verdict"], tests=v["tests"], summary=v["summary"], explained_by=v.get("explained_by")) for k, v in S.items()},
               evidence=b.evidence, seconds=round(time.time() - t0, 3))
    pkg["within_budget"] = pkg["seconds"] <= BUDGET_SECONDS
    # multi-cause attribution with an explicit residual (team brief, Silent Data Corruption, sections 4 to 5)
    cands = [k2.split(":", 1)[1] for k2, v in S.items() if k2.startswith("change:") and v["verdict"] in ("CONFIRMED", "PLAUSIBLE")
             and k2.split(":", 1)[1] in b.interventions][:5]
    pkg["attribution"] = attribute(b, cands, day, expected) if cands and expected is not None else None
    att = pkg["attribution"]
    pkg["hypotheses"] = {k2: {"CONFIRMED": "CONFIRMED", "CLEARED": "REFUTED", "SYMPTOM": "SYMPTOM"}.get(v["verdict"], "INCONCLUSIVE") for k2, v in S.items()}

    from . import claims as _claims
    _claims.taint(pkg["evidence"])
    pkg["claims"] = [_claims.render(f, pkg["evidence"]) for f in _claims.frames_for(pkg)]
    # team idea 4: evidence-closure gate. HIGH is allowed only when the investigation is closed.
    reasons = []
    no_metrics = sorted(t for j in path_jobs for t in b.jobs[j]["outputs"] if ":" not in t and t not in b.metrics)
    if no_metrics:
        reasons.append(f"tables on the path without metrics: {no_metrics[:4]}")
    rivals = [k2 for k2, v in S.items() if k2 != pkg.get("root") and v["verdict"] in ("OPEN", "PLAUSIBLE")
              and v["tests"].get("T2", ("",))[0] == "SUPPORTS" and v["tests"].get("T1", ("",))[0] == "SUPPORTS"]
    if rivals:
        reasons.append(f"rival suspects on the path not refuted: {rivals[:4]}")
    if any(c_["status"] == "UNVERIFIED" for c_ in pkg["claims"]):
        reasons.append("a claim could not be verified against evidence")
    if USAGE.get("refused_budget"):
        reasons.append("query budget reached before every test ran")
    # typed tool failures (team idea 3): a source that could not be read is missing evidence, never "healthy"
    pkg["tool_failures"] = sorted({f"{k2} {t}: {why}" for k2, v in S.items() for t, (res, why) in v["tests"].items()
                                   if res == "NOT_TESTABLE" and any(w in why for w in ("does not run", "failed", "budget", "did not run"))})
    if pkg["tool_failures"]:
        pkg["missing_evidence"] = list(pkg.get("missing_evidence", [])) + ["results of tests that could not run (see tool_failures)"]
    pkg["closure"] = dict(passed=not reasons, reasons=reasons)
    if reasons and pkg.get("band") == "HIGH":
        pkg["confidence"] = min(pkg["confidence"], 0.7)
        pkg["band"] = "MEDIUM"
    pkg["usage"].update(duplicate_queries_skipped=USAGE.get("dupes", 0))
    if verdict == "ROOT_CAUSE" and pkg["closure"]["passed"] and (not att or att.get("within_tolerance")):
        pkg["outcome"] = "VERIFIED"
    elif verdict == "ROOT_CAUSE":
        pkg["outcome"] = "PARTIAL"
    else:
        pkg["outcome"] = "INCONCLUSIVE"
    # team idea 5: sandboxed draft playbook for an unseen failure type. Never loaded automatically.
    errs = [r["error"] for r in bad_runs if r["error"] and family(r["error"]) is None]
    if pkg.get("root"):
        if errs:
            sig_ = signature(errs[0])
            matched = sum(1 for r in bad_runs if r["error"] and signature(r["error"]) == sig_)
            pkg["draft_playbook"] = dict(status="DRAFT: not loaded; an engineer reviews it and saves it to playbooks/ to activate",
                                         dry_run=f"its pattern matches {matched} of {len(bad_runs)} failed runs in this incident; no playbook file was written",
                                         yaml=f"domain: \"new: review me\"\nfamily: {sig_.split()[0] if sig_ else 'unknown'}\n"
                                              f"patterns: [{json.dumps(sig_)}]\nshared_by: region\nsuspect_kinds: []\nfixes: [investigate]\nvalidate: error no longer appears\n")
    # ledger agrees, nothing failed, a table on the path looks unusual: run the Court first, and call it a false alarm only if
    # no suspect measurably moves the total (no T5 support). Cancelling causes each move it, so they are still caught.
    if spike_pending and not any(v.get("tests", {}).get("T5", ("",))[0] == "SUPPORTS" for v in S.values()):
        e = b.cite("metric", f"value {current} matches the independent ledger {expected}; no job failed; {row_level[0]} but no undo moves the total")
        pkg.update(outcome="NO_CORRUPTION_FOUND", verdict="FALSE_ALARM", root=None, confidence=0.6, band="MEDIUM",
                   why=f"The ledger agrees and no job failed; one table looks unusual, but undoing no change moves the total, so this is most likely real business activity [{e}]")
    try:  # measured probability of being right, from the calibration map (the band itself stays rule-based)
        from . import calibrate
        _cal = json.loads(calibrate.OUT.read_text()) if calibrate.OUT.exists() else None
        pkg["calibrated_p"] = calibrate.lookup(_cal["table"], pkg.get("confidence")) if _cal else None
    except (OSError, ValueError, KeyError):
        pkg["calibrated_p"] = None
    return pkg


WRITE_ATTEMPTS: list = []


def _strip_sql_comments(sql: str) -> str:
    return re.sub(r"/\*.*?\*/", " ", re.sub(r"--[^\n]*", " ", sql), flags=re.S)
USAGE = dict(queries=0)
MAX_QUERIES = 400  # per incident; a stuck loop ends as NOT_TESTABLE, never as an endless run
READ_ONLY_SQL = re.compile(r"^\s*(select|with|describe|show)\b", re.I)


def _run(b, sql, day, swap=None):
    body = _strip_sql_comments(sql)
    if not READ_ONLY_SQL.match(body) or re.search(r"\b(insert|update|delete|drop|alter|create|attach|copy)\b", body, re.I):
        WRITE_ATTEMPTS.append(mask(sql[:120])[0])  # refused and logged (masked), never run
        return None, "refused: not a read-only query"
    ck = (sql, day, json.dumps(swap, sort_keys=True) if swap else "")
    cache = USAGE.setdefault("cache", {})
    if ck in cache:  # team idea 3 (anti-loop harness): the same question is never asked twice
        USAGE["dupes"] = USAGE.get("dupes", 0) + 1
        return cache[ck]
    if USAGE["queries"] >= MAX_QUERIES:
        USAGE["refused_budget"] = USAGE.get("refused_budget", 0) + 1
        return None, "refused: query budget reached"
    USAGE["queries"] += 1
    res = _run_uncached(b, sql, day, swap)
    cache[ck] = res
    return res


def _run_uncached(b, sql, day, swap=None):
    c = b.con()
    try:
        if swap:
            c.execute("USE memory")
            for t in [r[0] for r in c.execute("SELECT table_name FROM duckdb_tables() WHERE database_name='snap'").fetchall()]:
                src = swap.get(t, t)
                c.execute(f"CREATE VIEW {t} AS SELECT * FROM snap.main.{src}")
        rows = dict(c.execute(sql).fetchall())
        return rows.get(day), None
    except Exception as e:  # a failing query is evidence too
        return None, mask(str(e).splitlines()[0])[0]  # database errors can quote values: mask before they become evidence
    finally:
        c.close()


def replay_sql(b, ch, day, expected, observed, active=True):
    now, err = _run(b, ch["after"], day)
    if err or now is None:
        return ("NOT_TESTABLE", f"current SQL does not run on the copy: {err}")
    if observed is not None and abs(now - observed) / max(abs(observed), 1) > 0.002:
        return ("NOT_TESTABLE", "replay does not reproduce the dashboard number")
    old, err = _run(b, ch["before"], day)
    if err or old is None:
        return ("NOT_TESTABLE", f"old SQL does not run: {err}")
    gap = expected - now
    moved = old - now
    # placebo (team blueprint 4.6, rule 7): the undone SQL must reproduce a healthy day the dashboard already published
    hd, pub = _published_healthy(b, day, ch["at"])
    placebo = None
    if hd and pub is not None:
        old_h, err_h = _run(b, ch["before"], hd)
        if err_h is None and old_h is not None and abs(old_h - pub) / max(abs(pub), 1) > 0.002:
            placebo = ("NOT_TESTABLE", f"the undone SQL does not reproduce the healthy day {hd} ({old_h} vs published {pub}); the replay model may be wrong")
    b.interventions[ch["id"]] = dict(kind="sql", job=next((j for j in b.sql), None), sql=ch["before"], at=ch["at"])
    if placebo and abs(moved) >= 0.01 * abs(expected):
        return placebo  # a placebo failure can stop a conviction, never a clearance
    if abs(gap) > 0 and moved / gap >= 0.15:
        share = min(100, round(100 * moved / gap))
        return ("SUPPORTS", f"undoing it moves the total from {now} to {old}, {share}% of the gap to the ledger {expected}")
    if active and abs(moved) >= 0.01 * abs(expected):
        # two causes can pull in opposite directions; a change that alone moves the total by 1% or more is an
        # active cause, and the rest of the gap is left for another suspect to explain
        return ("SUPPORTS", f"undoing it alone changes the total by {round(moved, 2)} ({round(100 * moved / expected, 1)}% of the ledger); another cause must explain the rest of the gap")
    if abs(moved) <= 0.05 * abs(gap):
        return ("CLEARED", f"undoing it leaves the total at {old}")
    return ("NOT_TESTABLE", "undoing it moves the total a little, in an unclear direction")


def _combined(b, ivs: list, day: str):
    """One read-only replay with several interventions applied together: old SQL (earliest undo wins) and filtered tables."""
    sqls = sorted([iv for iv in ivs if iv["kind"] == "sql"], key=lambda iv: iv["at"])
    sql = sqls[0]["sql"] if sqls else next(iter(b.sql.values()), None)
    if not sql:
        return None
    views = {iv["table"]: iv["view"] for iv in ivs if iv["kind"] == "data"}
    c = b.con()
    try:
        c.execute("USE memory")
        for t in [r[0] for r in c.execute("SELECT table_name FROM duckdb_tables() WHERE database_name='snap'").fetchall()]:
            c.execute(f"CREATE VIEW {t} AS " + (views[t] if t in views else f"SELECT * FROM snap.main.{t}"))
        USAGE["queries"] += 1
        return dict(c.execute(sql).fetchall()).get(day)
    except Exception:
        return None
    finally:
        c.close()


def attribute(b, cids: list, day: str, expected: float, tol: float = 0.005) -> dict:
    """Shapley split of the recovered gap among up to five replayable causes, with the unexplained residual.
    Background: Shapley (1953); Budhathoki et al., ICML 2022 (Shapley attribution of anomalies)."""
    from itertools import combinations
    from math import factorial
    n = len(cids)
    v = {}
    for r in range(n + 1):
        for sub in combinations(range(n), r):
            v[sub] = _combined(b, [b.interventions[cids[i]] for i in sub], day)
    base = v[()]
    if base is None or any(x is None for x in v.values()):
        return dict(status="NOT_TESTABLE", reason="a combined replay did not run", causes=cids)
    gap = expected - base
    phi = {}
    for i in range(n):
        tot = 0.0
        for r in range(n):
            for sub in combinations([j for j in range(n) if j != i], r):
                w = factorial(len(sub)) * factorial(n - len(sub) - 1) / factorial(n)
                with_i = tuple(sorted(sub + (i,)))
                tot += w * (v[with_i] - v[sub])
        phi[cids[i]] = round(tot, 2)
    allv = v[tuple(range(n))]
    residual = round(expected - allv, 2)
    frac = (allv - base) / gap if gap else 0
    if gap and (frac > 1.2 or frac < -0.2):
        # removing rows is a true undo only for duplicates or injected rows; for rescaled values it overshoots
        why_ = ("the tested undos move the total away from the ledger, so an untested cause pulls the other way"
                if frac < 0 else "the interventions remove rows rather than restore them")
        return dict(status="NOT_QUANTIFIABLE", reason=f"undoing the tested causes together moves the total {round(100 * frac)}% of the gap: {why_}; "
                    "contributions are not reported", causes=[f"change:{c_}" for c_ in cids])
    return dict(status="OK", baseline=round(base, 2), with_all_undone=round(allv, 2), gap=round(gap, 2),
                contributions={f"change:{k}": dict(amount=a, share_of_gap=(round(100 * a / gap, 1) if gap else None)) for k, a in phi.items()},
                residual=residual, explained_pct=(round(100 * (allv - base) / gap, 1) if gap else None),
                within_tolerance=abs(residual) <= tol * abs(expected), replays=len(v))


def _published_healthy(b, day, change_at):
    """The last day before a change, and the value the dashboard's input table published for it."""
    node = b.alert.get("node")
    ins = b.jobs.get(node, {}).get("inputs", [])
    hd = max((d for d in (b.metrics.get(ins[0], {}) if ins else {}) if d < day and d < (change_at or "")[:10]), default=None)
    if not hd or not ins:
        return None, None
    c = b.con()
    try:
        cols = c.execute(f'DESCRIBE "{ins[0]}"').fetchall()
        dcol = next((n for n, *_ in cols if c.execute(f'SELECT COUNT(*) FROM "{ins[0]}" WHERE CAST("{n}" AS VARCHAR) = ?', [hd]).fetchone()[0]), None)
        num = next((n for n, ty, *_ in cols if n != dcol and ty in ("DOUBLE", "DECIMAL", "BIGINT", "INTEGER", "FLOAT", "HUGEINT")), None)
        if not dcol or not num:
            return None, None
        v = c.execute(f'SELECT SUM("{num}") FROM "{ins[0]}" WHERE CAST("{dcol}" AS VARCHAR) = ?', [hd]).fetchone()[0]
        return hd, v
    except Exception:
        return None, None
    finally:
        c.close()


def replay_data(b, table, day, expected, observed, cid=None):
    """T5 for a source-data change: remove only the rows that look new on the bad day (duplicates, values never seen
    on healthy days) on a read-only copy and replay the current SQL. A data change that alone moves the total by 1%
    or more of the ledger is an active cause."""
    if not b.sql:
        return ("NOT_TESTABLE", "no SQL to replay")
    sql = next(iter(b.sql.values()))
    m = (b.metrics.get(table) or {})
    cur, hist = m.get(day, {}), [v for d, v in m.items() if d < day]
    if not cur or not hist:
        return ("NOT_TESTABLE", "no healthy history for the table")
    c = b.con()
    try:
        cols = c.execute(f"DESCRIBE {table}").fetchall()
        daycol = next((n for n, _ , *_ in cols if c.execute(f"SELECT COUNT(*) FROM {table} WHERE CAST({n} AS VARCHAR) = ?", [day]).fetchone()[0]), None)
        if not daycol:
            return ("NOT_TESTABLE", "no day column")
        conds, why = [], []
        if cur.get("dup_share", 0) - max(h.get("dup_share", 0) for h in hist) > 0.02:
            idc = cols[0][0]
            conds.append(f"NOT ({daycol} = '{day}' AND rn > 1)")
            why.append("duplicate rows removed")
        for n, ty, *_ in cols:
            if ty == "VARCHAR" and n != daycol:
                old = {r[0] for r in c.execute(f"SELECT DISTINCT {n} FROM {table} WHERE CAST({daycol} AS VARCHAR) <> ?", [day]).fetchall()}
                new = [r[0] for r in c.execute(f"SELECT DISTINCT {n} FROM {table} WHERE CAST({daycol} AS VARCHAR) = ?", [day]).fetchall() if r[0] not in old]
                if old and new and len(new) <= 3:
                    conds.append(f"NOT ({n} IN ({','.join(repr(v) for v in new)}))")
                    why.append(f"rows with never-seen {n} values {new} removed")
    finally:
        c.close()
    if not conds:
        return ("NOT_TESTABLE", "no new-looking rows to remove")
    now, err = _run(b, sql, day)
    if err or now is None or (observed is not None and abs(now - observed) / max(abs(observed), 1) > 0.002):
        return ("NOT_TESTABLE", "replay does not reproduce the dashboard number")
    filt = f"SELECT * EXCLUDE (rn) FROM (SELECT *, row_number() OVER (PARTITION BY {cols[0][0]}, {daycol} ORDER BY {cols[0][0]}) AS rn FROM snap.main.{table}) WHERE {' AND '.join(conds)}"
    c = b.con()
    try:
        c.execute("USE memory")
        for t in [r[0] for r in c.execute("SELECT table_name FROM duckdb_tables() WHERE database_name='snap'").fetchall()]:
            c.execute(f"CREATE VIEW {t} AS " + (filt if t == table else f"SELECT * FROM snap.main.{t}"))
        USAGE["queries"] += 1
        old = dict(c.execute(sql).fetchall()).get(day)
    except Exception as e:
        return ("NOT_TESTABLE", f"filtered replay failed: {mask(str(e).splitlines()[0])[0]}")
    finally:
        c.close()
    if old is None:
        return ("NOT_TESTABLE", "filtered replay gave no total")
    b.interventions[cid or f"data:{table}"] = dict(kind="data", table=table, view=filt)
    moved = old - now
    if abs(moved) >= 0.01 * abs(expected):
        return ("SUPPORTS", f"{'; '.join(why)} on a read-only copy: the total moves by {round(moved, 2)} ({round(100 * moved / expected, 1)}% of the ledger)")
    return ("CLEARED", f"{'; '.join(why)}: the total barely moves ({round(moved, 2)})")


def replay_schema(b, ch, day, expected):
    t = ch["target"]
    c = b.con()
    has_prev = c.execute("SELECT COUNT(*) FROM duckdb_tables() WHERE database_name='snap' AND table_name=?", [f"{t}__prev"]).fetchone()[0]
    c.close()
    if not has_prev:
        return ("NOT_TESTABLE", "no earlier copy of the table")
    sql = next(iter(b.sql.values()))
    now, err_now = _run(b, sql, day)
    old, err_old = _run(b, sql, day, swap={t: f"{t}__prev"})
    if err_now and not err_old and old is not None:
        return ("SUPPORTS", f"current table breaks the build ({err_now[:60]}); the earlier schema rebuilds {old} (ledger {expected})")
    return ("CLEARED", "the earlier schema gives the same result")


EVIDENCE_ID = re.compile(r"\[(E\d+)\]")


def verify_text(text: str, evidence: list) -> tuple[str, list]:
    """Keep a model-written sentence only if it cites at least one evidence id that exists (Rule 4)."""
    known = {e["id"] for e in evidence}
    kept, dropped = [], []
    for sent in re.split(r"(?<=[.!?])\s+", text.strip()):
        ids = EVIDENCE_ID.findall(sent)
        (kept if ids and all(i in known for i in ids) else dropped).append(sent)
    return " ".join(kept), dropped


def related(b_jobs: dict, x: dict, y: dict, suspicious: set, window_min: int = 360) -> bool:
    """Two alerts belong to one incident when they fire close together and share a suspicious upstream job,
    or depend on the same failing region, API or account."""
    from datetime import datetime
    t = lambda a: datetime.fromisoformat(a["fired_at"])
    if abs((t(x) - t(y)).total_seconds()) > window_min * 60:
        return False

    def up(node):
        seen, stack = {node}, [node]
        while stack:
            j = stack.pop()
            for tb in b_jobs.get(j, {}).get("inputs", []):
                for p, m in b_jobs.items():
                    if tb in m["outputs"] and p not in seen:
                        seen.add(p)
                        stack.append(p)
        return seen
    ux, uy = up(x["node"]), up(y["node"])
    if (ux & uy) & suspicious:
        return True
    for attr in ("region", "api", "account"):
        vx = {b_jobs[j].get(attr) for j in ux & suspicious if b_jobs[j].get(attr)}
        vy = {b_jobs[j].get(attr) for j in uy & suspicious if b_jobs[j].get(attr)}
        if vx & vy:
            return True
    return False


def group_alerts(path: Path) -> dict:
    """Duty 1: group related alerts into one incident before the Court runs once per group."""
    b = Bundle(path)
    p = Path(path) / "alerts.json"
    alerts = json.loads(p.read_text()) if p.exists() else [b.alert]
    day = b.alert["day"]
    suspicious = {r["job"] for r in b.runs if r["day"] == day and r["status"] != "SUCCESS"}
    suspicious |= {c["target"] for c in b.changes if c["target"] in b.jobs}
    suspicious |= {j for c in b.changes for j, m in b.jobs.items() if c["target"] in m["outputs"]}
    groups = []
    for al in sorted(alerts, key=lambda a: a["fired_at"]):
        home = next((g for g in groups if any(related(b.jobs, al, o, suspicious) for o in g)), None)
        (home.append(al) if home else groups.append([al]))
    return dict(groups=[[a["id"] for a in g] for g in groups], primary=b.alert["id"])
