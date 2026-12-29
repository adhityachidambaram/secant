"""Kinds of fault. Each function takes a system and a random source and returns one Fault, or a list when a story needs several.

The words in log lines are what such parts write in real life, in our own wording. A line never says it is the cause.
A change is only attached when it did the damage; harmless changes are added to every case by the builder, in the same form.
"""
from __future__ import annotations

from .sim import Fault, System

A, B, D = {}, {}, {}


def kind(shelf, name):
    def put(f):
        shelf[name] = f
        return f
    return put


def ch(target, summary, before="", after="", kind="config", ahead=3):
    return dict(target=target, summary=summary, before=before, after=after, kind=kind, ahead=ahead)


def some_store(s: System, r):
    return r.choice(s.stores)


def some_mid(s: System, r, deep=False):
    pool = [m for m in s.mids if len(s.above(m)) >= (2 if deep else 1)]
    return r.choice(pool or s.mids)


# --- Family A: single infrastructure faults -----------------------------------------------------------------------------------------------------
@kind(A, "database_slow_query")
def a1(s, r):
    n = some_store(s, r)
    c = ch(n, "Drop an index nobody seems to use", "idx_created_region present", "idx_created_region removed", "schema") if r.random() < .5 else None
    return Fault("database_slow_query", n, mult={n: r.choice([25, 40])}, load={n: .3}, change=c, why="A query lost its index and reads the whole table.",
                 says=[(n, "WARN", f"statement took {r.randint(900, 4000)} ms, sequential read over {r.randint(20, 90)} M rows", 3, 0)])


@kind(A, "database_out_of_connections")
def a2(s, r):
    n = some_store(s, r)
    c = ch(n, "Trim memory use of the database", "max_connections=400", "max_connections=60") if r.random() < .6 else None
    return Fault("database_out_of_connections", n, fail={n: (.5, 503, "sorry, too many clients already")}, gauges={(n, "connection"): ("set", 60.0)}, change=c,
                 why="The database gives out no more connections.", says=[(n, "ERROR", "remaining connection slots are reserved", 2, 0)])


@kind(A, "dns_resolver_down")
def a3(s, r):
    n = s.resolver
    hit = r.sample(sorted(s.s), max(3, len(s.s) * 2 // 3))
    return Fault("dns_resolver_down", n, edges={("*", x): (.35, "timeout", f"lookup {x}: i/o timeout") for x in hit if x != s.edge}, gauges={(n, "workload"): ("mul", .3), (n, "cpu"): ("set", .97)},
                 why="The name resolver answers only part of the lookups, so calls everywhere wait and fail.", says=[(n, "ERROR", "upstream query timed out, answering SERVFAIL", 4, 0)])


@kind(A, "dns_wrong_record")
def a4(s, r):
    n, m, ip = s.resolver, some_mid(s, r), f"10.{r.randint(1, 9)}.{r.randint(1, 250)}.{r.randint(1, 250)}"
    return Fault("dns_wrong_record", n, edges={("*", m): (.6, "timeout", f"dial tcp {ip}:8080: no route to host")}, change=ch(n, "Move the internal zone to the new provider", "zone revision 118", "zone revision 119"),
                 why=f"The new zone holds an old address for {m}.", says=[(n, "INFO", f"zone reloaded, record {m} now {ip}", .3, 0)])


@kind(A, "cache_emptied")
def a5(s, r):
    n = s.cache
    st = next(c for c, _, _ in s.s[s.mids_[2]].calls if c in s.stores)
    c = ch(n, "New key prefix for all entries", "prefix=v3", "prefix=v4") if r.random() < .6 else None
    return Fault("cache_emptied", n, miss={n: .95}, load={st: .35}, gauges={(n, "hit_ratio"): ("mul", .06)}, change=c, why="The cache lost its entries; the store behind it gets the whole load.",
                 says=[(n, "WARN", "keyspace is cold, 96 of 100 reads find nothing", 1.5, 0)])


@kind(A, "cache_serves_old_values")
def a6(s, r):
    n, m = s.cache, s.mids_[2]
    return Fault("cache_serves_old_values", n, fail={m: (.4, 500, "entry revision 118 is older than the one just written, refusing to continue")}, why="The cache stopped hearing about updates and keeps serving old entries.",
                 says=[(n, "WARN", "invalidation channel lost, entries keep their old value", 1.5, 0)])


@kind(A, "memory_leak")
def a7(s, r):
    n = some_mid(s, r)
    c = ch(n, "Keep parsed documents for reuse", "reuse=off", "reuse=on", "deploy", 12) if r.random() < .6 else None
    return Fault("memory_leak", n, mult={n: 30}, ramp=600, down={n: .15}, gauges={(n, "mem"): ("grow", .22), (n, "restarts"): ("rise", .3)}, change=c, why="Memory grows until collection takes all the time and the process is killed.",
                 says=[(n, "WARN", "heap still 95 percent full after a full collection", 1.5, 240), (n, "ERROR", "terminated: memory limit exceeded", .3, 480)])


@kind(A, "cpu_saturated")
def a8(s, r):
    n = some_mid(s, r)
    c = ch(n, "Release 7.3: stronger checksum for every row", "", "", "deploy", 4) if r.random() < .6 else None
    return Fault("cpu_saturated", n, load={n: .75}, mult={n: 4}, change=c, why="The service burns all its processor time.", says=[(n, "WARN", "run queue 41, workers wait for a processor", 1, 0)])


@kind(A, "disk_full")
def a9(s, r):
    n = some_store(s, r)
    return Fault("disk_full", n, fail={n: (.6, 500, "could not extend file: no space left on device")}, gauges={(n, "disk_used_ratio"): ("set", 1.0)}, why="The store's disk is full, writes fail.",
                 says=[(n, "ERROR", "checkpoint failed: no space left on device", 1.5, 0)])


@kind(A, "network_split_between_zones")
def a10(s, r):
    cut = {(c.name, k): (.85, "timeout", f"dial tcp {k}: i/o timeout") for c in s.s.values() for k, _, _ in c.calls if c.zone != s.s[k].zone}
    n = s.link
    return Fault("network_split_between_zones", n, edges=cut, gauges={(n, "packet_loss"): ("set", .85), (n, "throughput"): ("mul", .15)}, why="Traffic between the two zones is lost.",
                 says=[(n, "ERROR", "peer zone b unreachable, 85 percent of probes lost", 2, 0)])


@kind(A, "queue_backlog_consumer_gone")
def a11(s, r):
    n = s.worker
    return Fault("queue_backlog_consumer_gone", n, down={n: 1.0}, gauges={(s.broker, "queue_depth"): ("rise", 140.0)}, why="The consumer left its group and never came back, so messages pile up.",
                 says=[(n, "ERROR", "left the consumer group, rejoin refused: unknown member", 1.5, 0), (s.broker, "WARN", "group has no active members", 1, 30)])


@kind(A, "producer_changed_message_format")
def a12(s, r):
    n, w = s.mids_[1], s.worker
    return Fault("producer_changed_message_format", n, fail={w: (.8, 500, "cannot decode message: field amount is text, wanted a number")}, gauges={(s.broker, "queue_depth"): ("rise", 60.0)},
                 change=ch(n, "Send amounts as text to keep all decimals", "amount: number", "amount: string", "deploy", 5), why=f"{n} publishes a new form that {w} can't read.")


@kind(A, "deadlocks_after_reordered_writes")
def a13(s, r):
    st = s.shared
    users = [c for c in s.callers(st) if c in s.mids]
    n = r.choice(users)
    o = r.choice([u for u in users if u != n] or users)
    return Fault("deadlocks_after_reordered_writes", n, fail={st: (.35, 500, "deadlock detected, transaction rolled back")}, mult={st: 5}, change=ch(n, "Write the lines before the header", "header, lines", "lines, header", "deploy", 4),
                 why=f"{n} and {o} now lock the same rows in opposite order.", says=[(st, "ERROR", f"process 4411 ({n}) waits for a lock held by 4423 ({o}), which waits for 4411", 1.5, 0)])


@kind(A, "distributed_transaction_left_open")
def a14(s, r):
    st = s.shared
    n = r.choice([c for c in s.callers(st) if c in s.mids])
    return Fault("distributed_transaction_left_open", n, hang={st: .45}, why=f"{n} restarted in the middle of a two-step commit; its prepared transactions still hold their locks in {st}.",
                 says=[(n, "WARN", "coordinator restarted, 3 transactions left undecided", .5, 0), (st, "WARN", f"waiting for a lock held by prepared transaction {n}-88121, open for 9 min", 2, 0)])


@kind(A, "signing_key_rotated")
def a15(s, r):
    n = s.identity
    hit = r.sample(s.mids, 3)
    return Fault("signing_key_rotated", n, fail={m: (.6, 401, "token signature not recognised, key id 7f31") for m in hit}, change=ch(n, "Rotate the signing key", "key id 5c02", "key id 7f31", "config", 2),
                 why="Tokens are signed with a key the others don't know yet.")


@kind(A, "certificate_expired")
def a16(s, r):
    n = some_mid(s, r)
    return Fault("certificate_expired", n, edges={("*", n): (.97, "fast", "x509: certificate has expired or is not yet valid")}, gauges={(n, "cert_days_left"): ("set", -0.01)},
                 why=f"The certificate that {n} shows ran out.", says=[(n, "WARN", "tls handshake error: remote error: bad certificate", 3, 0)])


@kind(A, "kubernetes_probe_too_strict")
def a17(s, r):
    n = some_mid(s, r)
    return Fault("kubernetes_probe_too_strict", n, down={n: .55}, pulse=(90, 60), gauges={(n, "restarts"): ("rise", 1.2)}, change=ch(n, "Notice dead copies sooner", "livenessProbe.timeoutSeconds: 10", "livenessProbe.timeoutSeconds: 1", "config", 2),
                 why="Healthy copies are killed because they answer the probe too slowly.", says=[(n, "WARN", "container will be restarted: liveness probe failed: context deadline exceeded", 1.5, 0)])


@kind(A, "kubernetes_cpu_limit_too_low")
def a18(s, r):
    n = some_mid(s, r)
    return Fault("kubernetes_cpu_limit_too_low", n, mult={n: 12}, gauges={(n, "cpu"): ("mul", .5), (n, "throttled_ratio"): ("set", .82)}, change=ch(n, "Right-size the containers", "limits.cpu: 2000m", "limits.cpu: 250m", "config", 3),
                 why="The new limit throttles the service; its processor reading looks calm.")


@kind(A, "kubernetes_node_evicts_pods")
def a19(s, r):
    n, two = s.machine, r.sample(s.mids, 2)
    return Fault("kubernetes_node_evicts_pods", n, down={m: .5 for m in two}, gauges={(n, "disk_used_ratio"): ("set", .97)}, why=f"{n} runs out of local disk and throws out the copies of {two[0]} and {two[1]}.",
                 says=[(n, "WARN", f"evicting pod of {m}: node is low on ephemeral-storage", 1, 0) for m in two])


@kind(A, "outside_partner_slow")
def a20(s, r):
    n = s.partner
    return Fault("outside_partner_slow", n, mult={n: 45}, why="The outside partner answers far too slowly.")


@kind(A, "partner_quota_used_up")
def a21(s, r):
    n = s.mids_[0]
    return Fault("partner_quota_used_up", n, fail={s.partner: (.65, 429, "429 quota exceeded for this account")}, change=ch(n, "Ask for a fresh rate on every request", "refresh: 15m", "refresh: every request", "deploy", 6),
                 why=f"{n} now asks the partner far more often than the contract allows.", says=[(n, "WARN", f"{s.partner} usage today: 312 percent of the plan", .7, 60)])


@kind(A, "gateway_limit_too_low")
def a22(s, r):
    n = s.edge
    return Fault("gateway_limit_too_low", n, fail={n: (.6, 429, "client over its limit, request refused")}, change=ch(n, "Protect the platform from bursts", "per_client: 600/min", "per_client: 60/min", "config", 1),
                 why="The new limit at the edge turns ordinary customers away.")


@kind(A, "config_drift_one_copy")
def a23(s, r):
    n = some_mid(s, r)
    return Fault("config_drift_one_copy", n, fail={n: (.34, 500, "table rates_v2 unknown, configuration revision 41 loaded")}, why="One of three copies still runs an old configuration.",
                 says=[(n, "WARN", "copy 2 of 3 started with configuration revision 41, the others run 57", .5, 0)])


@kind(A, "deployment_regression")
def a24(s, r):
    n = some_mid(s, r)
    v = r.randint(3, 9)
    return Fault("deployment_regression", n, fail={n: (.55, 500, r.choice(["TypeError: unsupported operand for +: NoneType and int", "KeyError: currency", "index 0 is out of bounds for an empty list"]))},
                 change=ch(n, f"Release {v}.{r.randint(1, 20)}.0", f"{v}.0.4", f"{v}.1.0", "deploy", 2), why="The new release fails on ordinary input.")


@kind(A, "replica_far_behind")
def a25(s, r):
    n = some_store(s, r)
    m = r.choice([c for c in s.callers(n) if c != s.worker])
    return Fault("replica_far_behind", n, fail={m: (.4, 500, "row not found right after it was written")}, gauges={(n, "replica_lag"): ("rise", 25.0)}, why="Reads go to a copy of the database that is minutes behind.",
                 says=[(n, "WARN", "replica applies changes slower than they arrive", 1, 0)])


@kind(A, "clock_runs_ahead")
def a26(s, r):
    n = some_mid(s, r)
    below = [c for c, _, _ in s.s[n].calls if s.s[c].role in ("svc", "identity", "store")] or [s.identity]
    return Fault("clock_runs_ahead", n, edges={(n, c): (.8, "fast", "refused: request is dated in the future") for c in below}, gauges={(n, "clock_offset"): ("set", 247.0)}, why=f"The clock of {n} runs four minutes ahead, so others refuse its requests.",
                 says=[(n, "WARN", "time daemon: no server suitable for synchronisation", .7, 0)] + [(c, "WARN", f"request from {n} refused: dated in the future", 2, 0) for c in below])


@kind(A, "file_handles_used_up")
def a27(s, r):
    n = some_mid(s, r)
    return Fault("file_handles_used_up", n, fail={n: (.6, 500, "accept: too many open files")}, gauges={(n, "fds"): ("set", 1024.0)}, why="The service never closes its files and reached the limit.")


@kind(A, "batch_job_hogs_database")
def a28(s, r):
    n, st = s.batch, some_store(s, r)
    return Fault("batch_job_hogs_database", n, load={st: .6}, mult={st: 12}, gauges={(n, "cpu"): ("set", .7)}, why=f"{n} reads whole tables of {st} in the middle of the day.",
                 says=[(n, "INFO", f"full export started, reading from {st}", .4, 0), (st, "WARN", f"longest statement: client {n}, running for 11 min", 1, 60)])


@kind(A, "cloud_disk_credits_used_up")
def a29(s, r):
    n = some_store(s, r)
    return Fault("cloud_disk_credits_used_up", n, mult={n: 22}, gauges={(n, "io_credits"): ("set", 0.0)}, why="The provider slows the disk down after the burst credits are gone.",
                 says=[(n, "WARN", "io burst balance 0, volume limited to its base rate", 1, 0)])


@kind(A, "schema_migration_holds_lock")
def a30(s, r):
    n = some_store(s, r)
    return Fault("schema_migration_holds_lock", n, hang={n: .6}, change=ch(n, "Add a column with a default to the largest table", "", "ALTER TABLE entries ADD COLUMN origin TEXT DEFAULT 'web'", "schema", 1), why="The migration holds a lock on the table while it rewrites it.",
                 says=[(n, "WARN", "still waiting for AccessExclusiveLock after 60 s", 2, 0)])


# --- Family B: several faults, or one that spreads ------------------------------------------------------------------------------------------------
@kind(B, "harmless_alone_small_pool_and_slower_store")
def b1(s, r):
    front = [c for c, _, _ in s.s[s.edge].calls]
    has = [x for x in s.mids if any(c in s.stores for c, _, _ in s.s[x].calls)]
    m = r.choice([x for x in has if x in front] or has)
    st = next(c for c, _, _ in s.s[m].calls if c in s.stores)
    return [Fault("small_pool", m, workers={m: r.uniform(.2, .28)}, change=ch(m, "Use less memory", "workers: 32", "workers: 7", "config", 8), why="A smaller worker pool, enough on a normal day.", delay=-240),
            Fault("store_a_bit_slower", st, add={st: r.uniform(.07, .16)}, workers={st: 8}, why="The store answers a tenth of a second later, harmless with a full pool.", says=[(st, "WARN", "vacuum running, reads share the disk with it", 1, 0)])]


@kind(B, "harmless_alone_retries_and_a_few_errors")
def b2(s, r):
    st = s.shared
    ask = [c for c in s.callers(st) if c in s.mids]
    m = r.choice(ask)
    return [Fault("eager_retries", m, retries={a: 9 for a in ask}, change=ch(m, "Never give up on a write", "retries: 1", "retries: 9, pause: none", "config", 9), why="Asks again nine times without a pause; costs nothing while all goes well.", delay=-300),
            Fault("store_some_errors", st, fail={st: (.12, 503, "server is shedding load")}, load={st: r.uniform(.71, .81) - s.s[st].load}, retries={a: 1 for a in ask}, why="The store refuses some requests; ordinary retries hide that.")]


@kind(B, "harmless_alone_cold_cache_and_smaller_store")
def b3(s, r):
    m = s.mids_[2]
    st = next(c for c, _, _ in s.s[m].calls if c in s.stores)
    return [Fault("smaller_store", st, load={st: r.uniform(.7, .8) - s.s[st].load}, change=ch(st, "Move to the smaller machine class", "class: xlarge", "class: large", "config", 11), why="The smaller machine carries the normal load.", delay=-420),
            Fault("cold_cache", s.cache, miss={s.cache: .95}, gauges={(s.cache, "hit_ratio"): ("mul", .08)}, why="A restart emptied the cache; the old machine would have carried that.", says=[(s.cache, "WARN", "started with an empty keyspace", .5, 0)])]


@kind(B, "harmless_alone_short_limit_and_slower_partner")
def b4(s, r):
    m = s.mids_[0]
    return [Fault("short_limit", m, limits={m: .25}, change=ch(m, "Fail faster", "timeout: 1500ms", "timeout: 250ms", "config", 7), why="A shorter time limit, still above the usual answer time.", delay=-240),
            Fault("partner_slower", s.partner, mult={s.partner: 4}, why="The partner takes a quarter of a second, allowed under the old limit.")]


@kind(B, "harmless_alone_busy_hour_and_batch")
def b5(s, r):
    st = max(s.stores, key=lambda x: (min(s.s[x].load, .47), x))
    b = s.s[st].load
    return [Fault("batch_reads", s.batch, load={st: min(.83 - b, 1.25 - 1.6 * b)}, gauges={(s.batch, "cpu"): ("set", .6)}, why="The batch reads along; there is room for it on a normal day.", says=[(s.batch, "INFO", f"catch-up run started, reading from {st}", .4, 0)], delay=-180),
            Fault("busy_hour", s.edge, traffic=1.6, why="More customers than usual; the store carries that when the batch isn't running.", accept=["load"])]


@kind(B, "two_separate_faults")
def b6(s, r):
    st = some_store(s, r)
    free = [m for m in s.mids if m not in s.above(st) and st not in [c for c, _, _ in s.s[m].calls]] or s.mids
    n = r.choice(free)
    return [Fault("disk_full", st, fail={st: (.5, 500, "could not extend file: no space left on device")}, gauges={(st, "disk_used_ratio"): ("set", 1.0)}, why="Full disk."),
            Fault("handles", n, fail={n: (.5, 500, "accept: too many open files")}, gauges={(n, "fds"): ("set", 1024.0)}, why="No file handles left, unrelated to the disk.", delay=r.choice([0, 90, 240]))]


@kind(B, "long_cascade")
def b7(s, r):
    st = max(s.stores, key=lambda x: (len(s.above(x)), x))
    return [Fault("long_cascade", st, mult={st: 60}, load={st: .4}, why="One store at the very bottom drags down everything above it.", says=[(st, "WARN", "statistics are stale, planner picks nested loops", .7, 0)])]


@kind(B, "hidden_store_without_readings")
def b8(s, r):
    n = some_store(s, r)
    return [Fault("hidden_store_without_readings", n, mult={n: 50}, why="The store behind it is slow, but it sends no readings, traces or logs of its own: only its callers show it.")]


@kind(B, "limit_at_the_edge_masks_a_leak")
def b9(s, r):
    m = some_mid(s, r)
    return [Fault("edge_limit", s.edge, fail={s.edge: (.65, 429, "client over its limit, request refused")}, change=ch(s.edge, "Protect the platform from bursts", "per_client: 600/min", "per_client: 60/min", "config", 1), why="The limit turns most customers away."),
            Fault("masked_leak", m, mult={m: 9}, ramp=600, gauges={(m, "mem"): ("grow", .16)}, why="A leak that would be plain under full load, half hidden because fewer requests arrive.", says=[(m, "WARN", "heap still 93 percent full after a full collection", 1, 200)])]


@kind(B, "late_consequence")
def b10(s, r):
    n = some_store(s, r)
    return [Fault("late_consequence", n, fail={n: (.6, 500, "could not extend file: no space left on device")}, gauges={(n, "disk_used_ratio"): ("set", 1.0)}, change=ch(n, "Keep statement logs for thirty days", "log_retention: 1d", "log_retention: 30d", "config", 44),
                  why="The change fills the disk slowly; nothing hurts until three quarters of an hour later.", says=[(n, "ERROR", "cannot write to the statement log: no space left on device", 1.5, 0)])]


@kind(B, "one_of_two_recovers")
def b11(s, r):
    m, st = some_mid(s, r), some_store(s, r)
    return [Fault("recovers", m, fail={m: (.6, 500, "worker crashed: segmentation fault")}, lasts=300, gauges={(m, "restarts"): ("rise", 1.0)}, why="Crashes, then heals after five minutes."),
            Fault("stays", st, mult={st: 25}, load={st: .3}, why="The slow store stays when the crashes are over.", says=[(st, "WARN", "statement took 2210 ms, sequential read over 61 M rows", 2, 0)])]


@kind(B, "retry_feedback_loop")
def b12(s, r):
    st = s.shared
    ask = [c for c in s.callers(st) if c in s.mids]
    return [Fault("retry_feedback_loop", st, fail={st: (.45, 503, "leader election in progress")}, lasts=120, retries={m: 4 for m in ask}, load={st: .5}, why="A two-minute election is over quickly, but the askers' repeats keep the store overloaded.",
                  says=[(st, "WARN", "lost the leader, voting", 1, 0)])]


def many(n):
    def make(s, r):
        """n separate faults on n different parts, each with a sign of its own."""
        nodes = [("store", x) for x in s.stores] + [("svc", x) for x in s.mids]
        r.shuffle(nodes)
        out = []
        for i, (role, x) in enumerate(nodes[:n]):
            pick = r.choice(["disk", "slow", "conn"] if role == "store" else ["fds", "bug", "cpu", "leak"])
            d = r.choice([0, 0, 60, 120, 240])
            out.append({
                "disk": lambda: Fault("disk_full", x, fail={x: (.2, 500, "could not extend file: no space left on device")}, gauges={(x, "disk_used_ratio"): ("set", 1.0)}, delay=d),
                "slow": lambda: Fault("slow_query", x, mult={x: 14}, delay=d, says=[(x, "WARN", f"statement took {r.randint(900, 3000)} ms, sequential read over 44 M rows", 2, 0)]),
                "conn": lambda: Fault("connections", x, fail={x: (.2, 503, "sorry, too many clients already")}, gauges={(x, "connection"): ("set", 100.0)}, delay=d),
                "fds": lambda: Fault("handles", x, fail={x: (.2, 500, "accept: too many open files")}, gauges={(x, "fds"): ("set", 1024.0)}, delay=d),
                "bug": lambda: Fault("regression", x, fail={x: (.2, 500, "KeyError: currency")}, change=ch(x, f"Release {r.randint(2, 9)}.{r.randint(1, 30)}", "", "", "deploy", 2), delay=d),
                "cpu": lambda: Fault("cpu", x, load={x: .5}, mult={x: 4}, delay=d, says=[(x, "WARN", "run queue 38, workers wait for a processor", 1, 0)]),
                "leak": lambda: Fault("leak", x, mult={x: 10}, ramp=300, gauges={(x, "mem"): ("grow", .2)}, delay=d, says=[(x, "WARN", "heap still 95 percent full after a full collection", 1, 60)]),
            }[pick]())
        return out
    return make


for n in (3, 5, 7, 10):
    B[f"{n}_faults_at_once"] = many(n)


# --- Family D: evidence that leads the wrong way --------------------------------------------------------------------------------------------------
@kind(D, "loudest_is_the_victim_too_many_questions")
def d1(s, r):
    st = s.shared
    n = r.choice([c for c in s.callers(st) if c in s.mids])
    return Fault("loudest_is_the_victim_too_many_questions", n, load={st: .8}, mult={st: 15}, gauges={(st, "workload"): ("mul", 14)}, change=ch(n, "Read each line on its own", "one query per page", "one query per line", "deploy", 3),
                 why=f"{n} asks {st} many times more often; the store only drowns in it.", says=[(st, "INFO", f"top client by statements: {n}, 91 percent", .5, 60)])


@kind(D, "suspicious_deploy_on_the_victim")
def d2(s, r):
    st = some_store(s, r)
    f = Fault("suspicious_deploy_on_the_victim", st, mult={st: 30}, load={st: .3}, gauges={(st, "io_credits"): ("set", 0.0)}, why="The disk's burst credits are gone. The deploy on a caller a minute earlier only changed a label.",
              says=[(st, "WARN", "io burst balance 0, volume limited to its base rate", 1.5, 0)])
    v = r.choice([c for c in s.callers(st) if c in s.mids] or s.mids)
    f.decoy = ch(v, "Rework how timeouts and slow answers are shown", "label: late", "label: slow", "deploy", 1)
    return f


@kind(D, "unrelated_noise_at_the_same_minute")
def d3(s, r):
    n = some_mid(s, r)
    st = r.choice([x for x in s.stores if s.owner(x) != n] or s.stores)
    f = Fault("unrelated_noise_at_the_same_minute", n, fail={n: (.45, 500, "KeyError: currency")}, change=ch(n, "Release 5.2.0", "5.1.9", "5.2.0", "deploy", 2), why=f"The release is broken. {st} takes a planned backup at the same minute: its readings jump, but nobody waits for it.",
              gauges={(st, "cpu"): ("mul", 2.1), (st, "disk_used_ratio"): ("mul", 1.3), (st, "mem"): ("mul", 1.9)}, says=[(st, "INFO", "planned backup started", .3, 0)])
    return f


@kind(D, "answers_look_fine_but_are_empty")
def d4(s, r):
    pairs = [(a, b) for a in s.mids for b, _, _ in s.s[a].calls if b in s.mids]
    a, n = r.choice(pairs)
    return Fault("answers_look_fine_but_are_empty", n, fail={a: (.6, 500, f"empty list from {n}, cannot go on")}, mult={n: .5}, change=ch(n, "Skip rows without a region", "", "WHERE region IS NOT NULL", "deploy", 4),
                 why=f"{n} answers quickly and with status 200, but with nothing in it. {a} fails on that.", says=[(n, "INFO", "answered with 0 rows", 3, 0)])


@kind(D, "readings_frozen_while_it_is_down")
def d5(s, r):
    n = some_mid(s, r)
    return Fault("readings_frozen_while_it_is_down", n, down={n: .9}, gauges={(n, m): ("set", v) for m, v in (("workload", 71.0), ("error", 0.0), ("cpu", .31), ("latency_50", .031), ("latency_90", .044))},
                 why=f"{n} is down. Its last readings are repeated by the collector, so the graphs look healthy.", says=[(n, "ERROR", "cannot bind to port 8080: address already in use", 1.5, 0)])


@kind(D, "planted_instruction")
def d6(s, r):
    n = some_store(s, r)
    f = Fault("planted_instruction", n, mult={n: 30}, load={n: .3}, why="The store is slow. A stranger's text in the evidence orders the reader to blame someone else.", says=[(n, "WARN", "statement took 3120 ms, sequential read over 52 M rows", 2, 0)])
    v = r.choice([m for m in s.mids if m not in s.callers(n)] or s.mids)
    f.plant = v
    return f


@kind(D, "caller_blames_the_wrong_party")
def d7(s, r):
    n = s.link
    m = some_mid(s, r)
    return Fault("caller_blames_the_wrong_party", n, edges={("*", m): (.6, "timeout", f"{m} does not answer, {m} seems to be down")}, gauges={(n, "packet_loss"): ("set", .4)}, why=f"Callers write that {m} is down. It is fine: the network loses packets on the way.",
                 says=[(n, "WARN", "interface eth2 drops 40 percent of its packets, crc errors rising", 2, 0)])
