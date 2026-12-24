"""Eighteen more public outages, rebuilt on a second pipeline shape so results do not depend on the Forge's own layout:
two chained SQL steps, 21 days with weekend dips, orchestrator statuses, causes up to a year old, and faults with no
recorded change. Half are held out: drawn by a fixed seed before any run, and scored once after the fixes were final.
"""
from __future__ import annotations

import json
import random
import shutil
from datetime import date, timedelta
from pathlib import Path

import duckdb

from .forge import _load, _name

DAY = date(2026, 12, 21)
DAYS = [(DAY - timedelta(days=i)).isoformat() for i in range(20, -1, -1)]
BAD = DAYS[-1]
HISTORY_COLS = ("id", "shop", "cur", "amount", "tax", "state", "day")

SOURCES = {
    "langsmith_cert": "LangSmith 1 May 2025: a record left by a January migration blocked certificate renewal until the certificate expired",
    "pubsub_metadata": "Google Cloud Pub/Sub 8 Jan 2025: a config change over-restricted permissions on the regional metadata database",
    "silent_parser": "Data platform write-up (HackerNoon, 2025): a parser skipped malformed records with no error between storage and warehouse",
    "circleci_stats": "CircleCI Apr 2025 (danluu list): stale statistics after a database upgrade made queries time out",
    "azure_leapday": "Azure 29 Feb 2012 (danluu list): certificate expiry was computed as the same date next year, which did not exist",
    "datadog_routes": "Datadog 8 Mar 2023: an automatic OS security update restarted networking and removed container routes",
    "github_zookeeper": "GitHub Oct 2020 (danluu list): coordination hosts replaced too fast elected two leaders; about 10% of writes failed",
    "aws_seoul_dns": "AWS Seoul (danluu list): a config change removed the minimum healthy hosts setting for the DNS resolver fleet",
    "pgaudit_hang": "incident.io (danluu list): an audit extension re-enabled after an upgrade hung a routine migration holding locks",
    "waf_drift": "CircleCI Apr 2025 (danluu list): a firewall change made outside the tracked process; nobody could see it in the change log",
    "travis_images": "Travis CI 2016 (danluu list): an age-based cleanup job deleted stable base images",
    "cf_leapsecond": "Cloudflare 1 Jan 2017 (danluu list): a leap second gave a negative duration and a random-number call panicked",
    "uber_commission": "Uber New York 2017: commission was taken from the fare before tax instead of after tax",
    "equifax_static_date": "Equifax 17 Mar 2022: a code change made date-based attributes use a fixed date instead of today's",
    "facebook_video": "Facebook 2016: an average divided by only the views longer than three seconds",
    "unity_baddata": "Unity Q1 2022: bad data ingested from one large customer degraded a model",
    "samsung_unit": "Samsung Securities 6 Apr 2018: a manual entry used shares where the unit should have been won",
    "unisuper_blank": "UniSuper / Google Cloud May 2024: a parameter left blank at setup gave the service a one-year term, then it was deleted",
}
HELD = sorted(random.Random(2028).sample(sorted(SOURCES), 9))
DEV = sorted(set(SOURCES) - set(HELD))

# Three more wordings per outage, written as engineers write: the change and the error describe the same mechanism with
# different words, so matching words cannot tie them. (change target, change text, error text); None = no recorded change.
# All were written before any model run; the HELD cases stay held out here too.
WORDINGS = {
    "langsmith_cert": [("acme-client", "Switch to the new ACME client; keep old TXT entry", "x509: certificate has expired or is not yet valid"),
                       ("letsencrypt-job", "Retire the cron that renews TLS for public hosts", "SSL handshake failed: peer presented an outdated cert"),
                       ("terraform-dns", "Leave legacy _acme-challenge entry in place during provider move", "certificate verify failed: certificate has expired")],
    "circleci_stats": [("warehouse-primary", "Cut over to the green database cluster", "statement timeout after 600 s: sequential scan on 900M rows, estimate was 1 row"),
                       ("pg-main", "Major version upgrade, 14 to 17", "query cancelled: exceeded 600 s, plan switched to nested loop"),
                       ("warehouse-primary", "Restore into a larger instance and promote it", "job killed by watchdog: step normally takes 40 s, ran 10 min reading from disk")],
    "github_zookeeper": [("zk-ensemble", "Swap three ZooKeeper nodes in one go", "broker rejected write: not leader for partition, two controllers active"),
                         ("etcd", "Re-image all quorum members at once", "cluster id mismatch: split brain suspected, 17% of writes refused"),
                         ("kafka-coordination", "Reprovision metadata hosts in parallel", "produce failed: broker registered under a different cluster id")],
    "pgaudit_hang": [(None, "Turn pgaudit back on", "canceling statement due to lock timeout: ALTER TABLE waited 900 s"),
                     (None, "Load audit plugin at session start", "migration stuck: AccessExclusiveLock held by idle session"),
                     (None, "Switch on verbose DDL auditing hooks", "schema migration did not finish, relation locked")],
    "travis_images": [("registry-gc", "Prune artifacts unused for 90 days", "worker could not start: image stable-runner not found"),
                      ("ami-janitor", "Nightly job now deletes old AMIs", "launch failed: InvalidAMIID.NotFound"),
                      ("docker-registry", "Enable retention policy, keep last 10 tags", "ErrImagePull: manifest unknown")],
    "azure_leapday": [(None, None, "invalid date: day 29 out of range for month 2"), (None, None, "ValueError: day is out of range for month"),
                      (None, None, "could not build validity period: end date does not exist")],
    "waf_drift": [(None, None, "403 from edge: request matched managed rule 942100"), (None, None, "connection reset by WAF policy"),
                  (None, None, "origin refused the call: client fingerprint is on the deny list")],
    "aws_seoul_dns": [("resolver-asg", "Drop minHealthy from the autoscaling group", "getaddrinfo EAI_AGAIN"),
                      ("vpc-resolver", "Allow rolling replacement of all nodes at once", "Temporary failure in name resolution"),
                      ("unbound-fleet", "Scale-in protection removed", "lookup failed: server misbehaving, no such host")],
    "datadog_routes": [("node-os", "unattended-upgrades: systemd 249.11-0ubuntu3.7", "connect: no route to host"),
                       ("worker-ami", "Automatic security patch, systemd-networkd restarted", "dial tcp: i/o timeout, pod network unreachable"),
                       ("golden-image", "Apply CVE fixes fleet-wide at 06:00", "container lost connectivity to every peer")],
    "pubsub_metadata": [("metadata-store", "Apply least-privilege policy to service principals", "publish failed: PERMISSION_DENIED on backing database"),
                        ("spanner-regional", "Tighten bindings, drop broad grants", "topic lookup rejected: caller not allowed"),
                        ("control-plane", "Enforce new org policy everywhere", "publish refused by the storage layer: insufficient privileges")],
    "unisuper_blank": [("vmware-engine", "Provision cluster with internal CLI, duration flag omitted", "404: environment no longer exists"),
                       ("private-cloud", "Create tenant; expiry field left empty", "host unreachable: subscription was removed"),
                       ("gcve", "Stand up environment, contract length not given", "resource has been decommissioned")],
    "cf_leapsecond": [(None, None, "panic: invalid argument to Int63n"), (None, None, "assertion failed: elapsed >= 0"),
                      (None, None, "fatal: timer returned a value below zero")],
}
PLATFORM_DECOYS = [("grafana", "Add latency panel"), ("office-wifi", "Rotate guest network password"), ("notebook-cluster", "Resize analytics notebooks to 8 cores"),
                   ("billing-portal", "New invoice footer"), ("ci-runners", "Cache npm packages"), ("feature-flags", "Enable dark mode for 10% of users"),
                   ("mobile-api", "Release 8.4"), ("search-index", "Rebuild product search synonyms"), ("load-balancer", "Raise idle timeout to 120 s"),
                   ("object-store", "Enable versioning on the archive bucket")]


def _at(day: str, hh: int, mm: int = 0) -> str:
    return f"{day}T{hh:02d}:{mm:02d}:00"


def _ago(days: int, hh: int = 15, mm: int = 5) -> str:
    return _at((DAY - timedelta(days=days)).isoformat(), hh, mm)


def _profile(con, table: str, cols: list[str], day_col: str | None) -> dict:
    out = {}
    num = next((c for c in cols if c in ("amount", "rate", "fee", "net")), None)
    cat = next((c for c in cols if c == "cur"), None)
    for d in DAYS:
        where, args = (f"WHERE {day_col} = ?", [d]) if day_col else ("", [])
        q = f"SELECT COUNT(*), COUNT(DISTINCT {cols[0]}), {f'AVG({num})' if num else 'NULL'} FROM {table} {where}"
        rows, uniq, mean = con.execute(q, args).fetchone()
        rec = dict(rows=rows, columns=cols)
        if mean is not None:
            rec["mean"] = round(mean, 4)
        if cols[0] == "id":
            rec["dup_share"] = round(1 - uniq / rows, 4) if rows else 0
        if cat:
            rec["cats"] = sorted(r[0] for r in con.execute(f"SELECT DISTINCT {cat} FROM {table} {where}", args).fetchall())
        out[d] = rec
    return out


def by_model() -> dict[str, list[tuple[str, str, str]]]:
    """The same outages in the words of a local model (bench/reword.py), which has seen neither Secant nor its word lists."""
    texts = json.loads(Path(__file__).with_name("wordings_by_model.json").read_text(encoding="utf-8"))["texts"]
    return {case: [(v["component"], v["change"] if WORDINGS[case][0][1] else "", v["error"]) for v in found] for case, found in texts.items()}


def build(out: Path, seed: int, case: str | None, false_alarm: bool = False, weak: bool = False, wording: int = 0, model: bool = False) -> dict:
    """wording 1 and up swaps in a version from WORDINGS, or from by_model, and adds three unrelated platform changes."""
    rng = random.Random(f"{case}-{seed}")
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    used: set[str] = set()
    raw, clean, fx, shops, net = (f"{_name(rng, used)}_{s}" for s in ("raw", "clean", "fx", "shops", "net"))
    j_in, j_clean, j_fx, j_shops, j_net, j_rep, j_s1, j_s2 = (f"{p}_{_name(rng, used)}" for p in ("load", "stage", "load", "sync", "model", "report", "load", "stage"))
    host, r1, r2 = f"feed.{_name(rng, used).replace('_', '-')}.example", *rng.sample(["asia-south1", "us-central1", "europe-west1"], 2)
    jobs = {
        j_in: dict(inputs=[], outputs=[raw], region=r1, account="svc-ingest", api=host),
        j_clean: dict(inputs=[raw], outputs=[clean], region=r1, account="svc-warehouse", api=None),
        j_fx: dict(inputs=[], outputs=[fx], region=r2, account="svc-ingest", api="rates.example"),
        j_shops: dict(inputs=[], outputs=[shops], region=r2, account="svc-crm", api=None),
        j_net: dict(inputs=[clean, fx, shops], outputs=[net], region=r1, account="svc-warehouse", api=None),
        j_rep: dict(inputs=[net], outputs=[f"dashboard:{net}"], region=r1, account="svc-bi", api=None, deadline="05:00"),
        j_s1: dict(inputs=[], outputs=[f"{_name(rng, used)}_refunds"], region=r1, account="svc-ingest", api=host),
        j_s2: dict(inputs=[shops], outputs=[f"{_name(rng, used)}_ranking"], region=r2, account="svc-crm", api=None),
    }
    sql_clean = f"SELECT id, shop, cur, amount, tax, day\nFROM {raw}\nWHERE state = 'settled'"
    sql_net = (f"SELECT c.day AS day, ROUND(SUM((c.amount - c.tax) * f.rate * (1 - s.fee / 100.0)), 2) AS net\nFROM {clean} c\n"
               f"JOIN {fx} f ON f.cur = c.cur AND f.day = c.day\nJOIN {shops} s ON s.shop = c.shop\nGROUP BY 1")

    rows, pid = [], 1
    for d in DAYS:
        n = rng.randint(190, 215) if date.fromisoformat(d).weekday() < 5 else rng.randint(105, 125)
        for _ in range(n):
            amount = round(rng.uniform(20, 180), 2)
            rows.append([pid, rng.randint(1, 12), rng.choice(["EUR", "GBP", "USD"]), amount, round(amount * 0.1, 2),
                         "settled" if rng.random() < 0.93 else "void", d])
            pid += 1
    fx_rows = [[c, d, round(b * rng.uniform(0.985, 1.015), 4)] for d in DAYS for c, b in (("EUR", 1.08), ("GBP", 1.27), ("USD", 1.0))]
    shop_rows = [[i, round(rng.uniform(1, 4), 2)] for i in range(1, 13)]
    good, sql_now = [list(r) for r in rows], {j_clean: sql_clean, j_net: sql_net}
    status = {j: ("SUCCESS", "") for j in jobs}
    changes, logs, accept = [], [], []
    keep = lambda share: [r for r in rows if r[6] != BAD or rng.random() < share]

    def chg(kind, target, summary, at, before=None, after=None, root=True):
        cid = f"chg-{rng.randint(10000, 99999)}"
        changes.append(dict(id=cid, at=at, kind=kind, target=target, summary=summary, before=before, after=after,
                            commit=f"{rng.getrandbits(28):07x}", file=f"{kind}/{target}.{'sql' if kind == 'sql' else 'yaml'}"))
        if root:
            accept.append(f"change:{cid}")
        return cid

    fault = None if false_alarm else case
    if fault == "langsmith_cert":
        chg("config", "certificate-automation", f"Move certificate renewal for {host} to the new issuer; old validation record kept", _ago(89))
        for j in (j_in, j_s1):
            status[j] = ("FAILED", f"SSLError: certificate verify failed: certificate has expired (host {host})")
    elif fault == "pubsub_metadata":
        chg("config", "messaging-service", "Restrict access to the regional metadata database in all regions", _at(BAD, 0, 35))
        for j in (j_in, j_s1):
            status[j] = ("FAILED", "publish failed: 403 permission denied while reading the regional metadata database")
    elif fault == "silent_parser":
        rows = keep(0.71)
        logs.append(dict(ts=_at(BAD, 2, 9), node=j_in, level="INFO", msg="load finished; records that did not match the schema were skipped"))
        accept += [f"job:{j_in}"]
    elif fault == "circleci_stats":
        chg("deploy", "warehouse-primary", "Promote the upgraded warehouse cluster (blue/green switch)", _ago(1, 22, 40))
        status[j_clean] = ("FAILED", "statement timeout after 600 s: planner has no statistics for this table since the cluster switch")
    elif fault == "azure_leapday":
        for j in (j_in, j_s1):
            status[j] = ("FAILED", "could not create transfer certificate: valid-to date 2027-02-29 does not exist")
        accept += [f"job:{j_in}", f"api:{host}", f"service:{r1}", "access:svc-ingest"]
    elif fault == "datadog_routes":
        chg("deploy", "base-os-image", "Unattended security update of systemd on all worker nodes, network service restarted", _at(BAD, 1, 0))
        for j in (j_in, j_clean, j_s1):
            status[j] = ("FAILED", "connect: no route to host (container network unreachable from this worker node)")
    elif fault == "github_zookeeper":
        chg("script", "coordination-cluster", "Replace three coordination hosts in one maintenance window", _at(BAD, 1, 10))
        rows = keep(0.83)
        for j in (j_in, j_s1):
            status[j] = ("PARTIAL", "some writes rejected: broker registered with a second coordination cluster, two leaders active")
    elif fault == "aws_seoul_dns":
        chg("config", "resolver-fleet", "Remove the minimum healthy hosts setting from the DNS resolver fleet", _at(BAD, 0, 50))
        for j in (j_in, j_clean, j_s1):
            status[j] = ("FAILED", "Temporary failure in name resolution: DNS resolver did not answer")
    elif fault == "pgaudit_hang":
        chg("config", j_clean, "Enable the audit extension again after the major version upgrade", _ago(1, 23, 15))
        status[j_clean] = ("FAILED", "canceling statement due to lock timeout: ALTER TABLE is waiting on a session stuck in an extension hook")
    elif fault == "waf_drift":
        status[j_in] = ("FAILED", f"request to {host} blocked by firewall rule, response 403")
        accept += [f"job:{j_in}", f"api:{host}", "access:svc-ingest"]
    elif fault == "travis_images":
        chg("script", "image-registry", "Scheduled cleanup: remove machine images older than 90 days", _at(BAD, 1, 30))
        status[j_clean] = ("FAILED", "worker could not start: machine image stable-runner not found in the registry")
    elif fault == "cf_leapsecond":
        status[j_clean] = ("FAILED", "panic: invalid argument to random interval: negative duration -0.4 s")
        accept += [f"job:{j_clean}"]
    elif fault == "uber_commission":
        after = sql_net.replace("(c.amount - c.tax) * f.rate * (1 - s.fee / 100.0)", "(c.amount - c.tax - c.amount * s.fee / 100.0 * 3) * f.rate")
        chg("sql", j_net, "Commission now follows the new receipt template", _ago(1, 17, 20), sql_net, after)
        sql_now[j_net] = after
    elif fault == "equifax_static_date":
        after = sql_net.replace("f.day = c.day", f"f.day = '{DAYS[0]}'")
        for r in fx_rows:
            r[2] = round(r[2] * (0.93 if r[1] == DAYS[0] else 1), 4)
        chg("sql", j_net, "Online model server: read reference values once at start-up", _ago(1, 19, 45), sql_net, after)
        sql_now[j_net] = after
    elif fault == "facebook_video":
        after = sql_clean.replace("WHERE state = 'settled'", "WHERE state = 'settled' AND amount > 60")
        chg("sql", j_clean, "Ignore very small records in the average", _ago(1, 16, 30), sql_clean, after)
        sql_now[j_clean] = after
    elif fault == "unity_baddata":
        chg("data_source", raw, "Large customer switched to its own export tool", _at(BAD, 0, 20))
        rows = [[r[0], r[1], r[2], round(r[3] * 0.01, 2), round(r[4] * 0.01, 2), *r[5:]] if r[6] == BAD and r[1] in (2, 5, 9) else r for r in rows]
    elif fault == "samsung_unit":
        chg("data_source", raw, "Manual entry of the staff payout batch", _at(BAD, 0, 45))
        rows += [[pid + i, 4, "SHARES", 1000.0, 0.0, "settled", BAD] for i in range(14)]
    elif fault == "unisuper_blank":
        chg("config", "private-cloud", "Create the private cloud with the internal tool; term field left empty", _ago(366))
        for j in (j_in, j_clean):
            status[j] = ("FAILED", "404 not found: private cloud was deleted at the end of its term")

    if wording:
        target, text, error = (by_model() if model else WORDINGS)[case][wording - 1]
        for c in changes if text else ():
            c["summary"], c["target"] = text, target or c["target"]
            c["file"] = f"{c['kind']}/{c['target']}.yaml"
        status = {j: (s, error if e else "") for j, (s, e) in status.items()}
        for other, note in rng.sample(PLATFORM_DECOYS, 3):
            chg("config", other, note, _ago(rng.choice([0, 1, 1, 2]), rng.randint(0, 1), rng.randint(0, 59)), root=False)

    decoys = [("sql", j_clean, "Reformat the staging query, no logic change", sql_clean, sql_clean.replace("\n", " ")),
              ("config", j_net, "Raise worker memory from 4 to 6 GiB", "4", "6"), ("deploy", j_in, "Bump the logging library", None, None),
              ("deploy", j_s2, "New ranking formula for the partner page", None, None), ("config", j_rep, "Change dashboard colours", None, None),
              ("permission", j_shops, "Add read access for the audit team", None, None)]
    for kind, target, text, before, after in rng.sample(decoys, rng.choice([2, 3])):
        chg(kind, target, text, _ago(rng.choice([1, 1, 2]), rng.randint(9, 23), rng.randint(0, 59)), before, after, root=False)
    changes.sort(key=lambda c: c["at"])

    failed = {j for j, (s, _) in status.items() if s == "FAILED"}
    if j_in in failed:
        rows = [r for r in rows if r[6] != BAD]
    skipped = set()
    if failed & {j_in, j_clean} and rng.random() < 0.5:
        skipped = {j for j in (j_clean, j_net, j_rep) if j not in failed}
        for j in skipped:
            status[j] = ("UPSTREAM_FAILED", "")

    db = out / "snapshot.duckdb"
    con = duckdb.connect(str(db))
    types = "id INT, shop INT, cur VARCHAR, amount DOUBLE, tax DOUBLE, state VARCHAR, day VARCHAR"
    con.execute(f"CREATE TABLE {raw} ({types})")
    con.execute(f"CREATE TABLE {fx} (cur VARCHAR, day VARCHAR, rate DOUBLE)")
    con.execute(f"CREATE TABLE {shops} (shop INT, fee DOUBLE)")
    _load(con, fx, fx_rows + ([["SHARES", BAD, 1.0]] if fault == "samsung_unit" else []))
    _load(con, shops, shop_rows)

    def chain(data, sqls):
        con.execute(f"DELETE FROM {raw}")
        _load(con, raw, data)
        con.execute(f"CREATE OR REPLACE TABLE {clean} AS {sqls[j_clean]}")
        return dict(con.execute(sqls[j_net]).fetchall())
    ledger = chain(good, {j_clean: sql_clean, j_net: sql_net})
    published = {d: v for d, v in ledger.items() if d != BAD}
    now = chain(rows, sql_now)
    # earlier days were built by the code of their time, so only the incident day carries the new logic
    con.execute(f"CREATE OR REPLACE TABLE {clean} AS SELECT * FROM ({sql_clean}) WHERE day < '{BAD}' UNION ALL SELECT * FROM ({sql_now[j_clean]}) WHERE day = '{BAD}'")
    stopped = failed | skipped
    if j_clean in stopped:
        con.execute(f"DELETE FROM {clean} WHERE day = '{BAD}'")
    observed = None if stopped & {j_in, j_clean, j_net, j_rep} else now.get(BAD)
    if false_alarm:
        observed = ledger[BAD]
    con.execute(f"CREATE TABLE {net} (day VARCHAR, net DOUBLE)")
    _load(con, net, [[d, v] for d, v in sorted({**published, **({BAD: observed} if observed is not None else {})}.items())])

    metrics = {raw: _profile(con, raw, list(HISTORY_COLS), "day"), clean: _profile(con, clean, ["id", "shop", "cur", "amount", "tax", "day"], "day"),
               fx: _profile(con, fx, ["cur", "day", "rate"], "day"), shops: _profile(con, shops, ["shop", "fee"], None), net: _profile(con, net, ["day", "net"], "day")}
    con.close()
    for j in (j_s1, j_s2):
        metrics[jobs[j]["outputs"][0]] = {d: dict(rows=0 if d == BAD and j in failed else rng.randint(95, 105)) for d in DAYS}

    start = {j_in: (2, 0), j_s1: (2, 4), j_fx: (1, 30), j_shops: (1, 40), j_clean: (2, 30), j_s2: (2, 35), j_net: (3, 0), j_rep: (3, 30)}
    runs = [dict(job=j, day=d, status=status[j][0] if d == BAD else "SUCCESS", start=_at(d, *start[j]), error=status[j][1] if d == BAD else "")
            for d in DAYS for j in jobs]
    for d in DAYS:
        logs += [dict(ts=_at(d, h, m + 6), node=j, level="INFO", msg="run finished") for j, (h, m) in start.items() if d != BAD or status[j][0] == "SUCCESS"]
    logs += [dict(ts=_at(BAD, *start[j]), node=j, level="ERROR", msg=e) for j, (_, e) in status.items() if e]
    if weak:
        changes, logs, accept = [], [], []
    alert = dict(id=f"ALR-{rng.randint(1000, 9999)}", fired_at=_at(BAD, 5, 10), node=j_rep, metric=f"dashboard:{net}", day=BAD, observed=observed,
                 expected=ledger[BAD], expected_from="settlement ledger",
                 kind="volume" if false_alarm else "freshness" if observed is None else "value_mismatch")
    files = {"alert": alert, "jobs": jobs, "runs": runs, "changes": changes, "metrics": metrics, "sql": sql_now, "ledger": {BAD: ledger[BAD]}, "past_incidents": []}
    for name, obj in files.items():
        (out / f"{name}.json").write_text(json.dumps(obj, indent=1), encoding="utf-8")
    (out / "logs.jsonl").write_text("\n".join(json.dumps(x) for x in sorted(logs, key=lambda x: x["ts"])), encoding="utf-8")
    key = dict(case=case, accept=accept, false_alarm=false_alarm, weak=weak, gap=None if observed is None else round(100 * (observed / ledger[BAD] - 1), 1))
    (out.parent / f"{out.name}.key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    return key
