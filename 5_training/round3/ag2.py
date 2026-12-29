import pickle, numpy as np, re
from data import CACHE
from secant_court.paths import asks_again
from export import load
from judge import tables
from train import answers
rows=[t for t in tables("teastore","own",side="choose") if t["copy"]=="whole" and (t["kind"]=="cache_stampede" or (t["source"]=="teastore"))]
nets=[load(n) for n in ("b_calm2_1","b_calm2_2")]
got=[answers([n],rows,f["use"],f["mid"],f["scale"]) for n,f in nets]
for i,t in enumerate(rows):
    fs=[f for f in CACHE.glob(("teastore" if t["source"]=="teastore" else "drawn")+"*"+t["name"].split("/")[-1]+".pkl")]
    o=pickle.loads(fs[0].read_bytes()); a=asks_again(o.spans,o.since)
    if len(a)!=1: continue
    n=next(iter(a)); p=np.mean([g[i][0] for g in got],0); q=np.mean([g[i][1] for g in got])
    print(t["source"],t["kind"],t["healthy"],a,"belief",round(float(p[t["nodes"].index(n)]),3),"nobody",round(float(q),3),"right" if [n]==o.right else "")
