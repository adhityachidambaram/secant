TH=3.0
import numpy as np, collections as C
from export import load, heated
from judge import tables
from train import ALL, answers
from features import COLUMNS
rows=tables(*ALL[1:]); names=["c_calm2sim05_1","c_calm2sim05_2","c_calm2sim05_3"]
nets=[load(n) for n in names]; g=[answers([n],rows,f["use"],f["mid"],f["scale"]) for n,f in nets]
got=heated([(np.mean([x[i][0] for x in g],0),float(np.mean([x[i][1] for x in g]))) for i in range(len(rows))],1.35)
j=COLUMNS.index("writes more"); k=C.defaultdict(lambda:[0,0,0])
for t,(p,q) in zip(rows,got):
    if p.max()>1.4*q: continue
    x=t["x"][:,COLUMNS.index("lines ratio")]; a=np.flatnonzero((x>TH)&(t["x"][:,j]>0))
    key=("healthy "+t["source"]) if t["healthy"] else t["kind"]; k[key][0]+=1
    if len(a)==1: k[key][1]+=1; k[key][2]+=bool(t["y"][a[0]])
for a,b in sorted(k.items(),key=lambda x:-x[1][1])[:16]: print(a,"net silent",b[0],"one loud",b[1],"right",b[2])
