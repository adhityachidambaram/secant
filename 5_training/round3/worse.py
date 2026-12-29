import numpy as np, sys, collections as C
from export import load, heated
from judge import tables, by_weights, TODAY
from train import answers
rows=[t for t in tables("own") if not t["healthy"]]
names=sys.argv[2:]; bar=float(sys.argv[1])
nets=[load(n) for n in names]; g=[answers([n],rows,f["use"],f["mid"],f["scale"]) for n,f in nets]
got=heated([(np.mean([x[i][0] for x in g],0),float(np.mean([x[i][1] for x in g]))) for i in range(len(rows))],1.3)
k=C.defaultdict(lambda:[0,0,0])
for t,(p,q) in zip(rows,got):
    a,b=by_weights(t,TODAY); x=k[t["kind"],"whole" if t["copy"]=="whole" else "less"]; x[0]+=1; x[1]+=bool(a.max()>b and t["y"][a.argmax()]); x[2]+=bool(p.max()>bar*q and t["y"][p.argmax()])
tot=C.defaultdict(lambda:[0,0,0])
for (kind,c),x in k.items(): tot[c]=[u+v for u,v in zip(tot[c],x)]
print(dict(tot))
for a,x in sorted(k.items(),key=lambda z:(z[1][2]-z[1][1])/z[1][0])[:14]: print(a,x)
