import pickle, collections as C, numpy as np
from data import CACHE
from secant_court.said import reports_trouble
R=C.defaultdict(list)
for f in sorted(CACHE.glob("*.pkl")):
    if f.name.startswith("rcaeval"): continue
    o=pickle.loads(f.read_bytes())
    if o.right and o.kind not in("log_spam",): continue
    if not o.lines: continue
    a=min(x[0] for x in o.lines); b=max(x[0] for x in o.lines); c=C.defaultdict(lambda:[0,0])
    for at,n,l,t,k in o.lines:
        if not reports_trouble(l,t): c[n][at>=o.since]+=k
    best=max((v[1]/max(b-o.since,1)/(v[0]/max(o.since-a,1)+.5),n,v) for n,v in c.items()) if c else (0,"",0)
    R[o.kind if o.right else "healthy "+o.source].append((round(best[0],1),best[1] in o.right,best[2]))
for k,v in R.items(): v.sort(key=lambda x:-x[0]); print(k,len(v),v[:9])
