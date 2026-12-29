"""Which way of predicting a group's total from smaller replays comes closest? Every group is really replayed."""
import sys, random, itertools, numpy as np
from concurrent.futures import ProcessPoolExecutor
import score, world
def one(seed):
    score.use('/root/work/fix8') if score.CODE is None else 0
    from secant_court.bundle import Bundle; from secant_court.replay import without; from secant_court.undo import sql_edits; from secant_court.edits import chain_to
    r = random.Random(seed); names = r.sample(sorted(world.FAULTS), 6); taken = {world.FAULTS[n][:2] for n in names}
    ag = [n for n in sorted(world.AGREED) if world.AGREED[n][:2] not in taken][:2]
    d = f'/tmp/sur{seed}'; key = world.make(d, seed, names, ag); b = Bundle(d); b.ctx.max_queries = 10**6
    u = []
    for job, ed in sql_edits(b).items():
        for i, c in enumerate(chain_to(b.sql[job], ed)):
            if key['names'][c['id']] not in world.QUIET: u.append(dict(kind='sql', job=job, current=b.sql[job], before=c['before'], after=c['after'], at=c['at'], order=i))
    n = len(u); day = b.alert['day']; import time; t = time.time()
    f = {S: without(b, [u[i] for i in S], day)[0] for k in range(n + 1) for S in itertools.combinations(range(n), k)}
    per = (time.time() - t) / len(f); L = abs(key['ledger']); now = f[()]; full = tuple(range(n))
    d1 = {i: f[(i,)] - now for i in range(n)}; r1 = {i: f[(i,)] / now for i in range(n)}
    P = lambda S: list(itertools.combinations(S, 2))
    m2 = {p: f[p] - now - d1[p[0]] - d1[p[1]] for p in P(full)}; q2 = {p: f[p] / now / r1[p[0]] / r1[p[1]] for p in P(full)}
    preds = dict(add=lambda S: now + sum(d1[i] for i in S), mult=lambda S: now * np.prod([r1[i] for i in S]), pair_add=lambda S: now + sum(d1[i] for i in S) + sum(m2[p] for p in P(S)), pair_mult=lambda S: now * np.prod([r1[i] for i in S]) * np.prod([q2[p] for p in P(S)]))
    out = {}
    for name, g in preds.items():
        for lo, hi in ((3, 3), (4, 5), (6, 8)):
            e = [abs(g(S) - v) / L for S, v in f.items() if lo <= len(S) <= hi]; out[name, lo] = (np.median(e), np.quantile(e, .9))
    return out, per
with ProcessPoolExecutor(3) as ex: res = list(ex.map(one, range(700, 709)))
for k in res[0][0]: print(k, 'median error % ', round(100 * float(np.median([r[0][k][0] for r in res])), 3), ' 90% of groups under %', round(100 * float(np.median([r[0][k][1] for r in res])), 3))
print('seconds a replay', np.mean([r[1] for r in res]))
