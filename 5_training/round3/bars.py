import numpy as np
from export import load, heated
from judge import tables, mark, score
from train import ALL, answers
rows=tables(*ALL[1:],side="choose"); nets=[load(f"c_calm2_{i}") for i in (1,2,3)]
g=[answers([n],rows,f["use"],f["mid"],f["scale"]) for n,f in nets]
got=heated([(np.mean([x[i][0] for x in g],0),float(np.mean([x[i][1] for x in g]))) for i in range(len(rows))],1.3)
for b in (1.0,1.4,2.0,2.5,3.0,4.0):
    out=mark(rows,got,b); f=lambda h,c:np.mean([np.mean(o["right"]) for (G,k),o in out.items() if (("healthy" in G or "calm" in G)==h) and (k==c)])
    print(b,round(score(out),4),"outages whole %.3f 0.25 %.3f 0.1 %.3f dmg %.3f | healthy whole %.3f 0.25 %.3f 0.1 %.3f dmg %.3f"%tuple(f(h,c) for h in (0,1) for c in ("whole","thin 0.25","thin 0.1","damaged")))
