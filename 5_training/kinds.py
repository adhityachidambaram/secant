import sys
from collections import defaultdict
import numpy as np
from export import load
from judge import tables, by_weights
from train import answers
import json
from pathlib import Path
rows=tables("own","rcaeval",side="choose"); nets=[load(n) for n in sys.argv[1:]]
got=[answers([n],rows,f["use"],f["mid"],f["scale"]) for n,f in nets]
w=np.array(json.loads((Path.home()/"data/refit.json").read_text()))
c=defaultdict(lambda:[0,0,0,0])
for i,t in enumerate(rows):
    if t["copy"] not in("whole","thin 0.25") or t["healthy"]: continue
    p=np.mean([g[i][0] for g in got],0); q=np.mean([g[i][1] for g in got]); o,oq=by_weights(t,w)
    k=(t["source"]+" "+t["kind"],t["copy"]); a=int(np.argmax(p)); c[k][0]+=1; c[k][1]+=bool(t["y"][a] and p[a]>q); c[k][2]+=bool(t["y"][a]); c[k][3]+=bool(t["y"][int(np.argmax(o))] and oq==0)
ks=sorted({k for k,_ in c})
print(f"{'':34} whole: n net(first) today | quarter: net today")
for k in ks:
    a,b=c[k,"whole"],c[k,"thin 0.25"]; print(f"{k:34} {a[0]:3} {a[1]:3}({a[2]:3}) {a[3]:3} | {b[1]:3} {b[3]:3}")
