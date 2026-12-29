"""Which outages of the choosing side a network misses, by kind. python why.py p0_1 [group source] """
import sys, collections as C, numpy as np
from export import load
from judge import tables
from train import ALL, answers
rows = tables(*sys.argv[2].split(","), side="choose")
net, f = load(sys.argv[1]); got = answers([net], rows, f["use"], f["mid"], f["scale"])
k = C.defaultdict(lambda: [0, 0, 0, 0])
for t, (p, q) in zip(rows, got):
    i = int(np.argmax(p)); named = p[i] > q
    x = k[(t["source"], t["kind"], "whole" if t["copy"] == "whole" else "less")]; x[0] += 1; x[1] += (not named) if t["healthy"] else bool(named and t["y"][i]); x[2] += not named; x[3] += p[i] > .9 and not t["y"][i]
for a, b in sorted(k.items(), key=lambda x: x[1][1] / x[1][0])[:30]: print(a, "right %d/%d, nobody named %d, sure wrong %d" % (b[1], b[0], b[2], b[3]))
