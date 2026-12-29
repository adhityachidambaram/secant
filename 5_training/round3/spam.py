import numpy as np, sys
from export import load, heated
from judge import tables
from train import answers
rows=[t for t in tables("own") if t["kind"] in sys.argv[1].split(",")]
for names in (["c_calm2_1","c_calm2_2","c_calm2_3"],["r2ship_%d_both"%i for i in range(1,6)]):
    nets=[load(n) for n in names]; g=[answers([n],rows,f["use"],f["mid"],f["scale"]) for n,f in nets]
    got=heated([(np.mean([x[i][0] for x in g],0),float(np.mean([x[i][1] for x in g]))) for i in range(len(rows))],1.3)
    for side in ("learn","choose"):
        for c in ("whole","thin 0.25","thin 0.1"):
            z=[(p[t["y"]].max(),q,p.argmax()) for t,(p,q) in zip(rows,got) if t["copy"]==c and t["side"]==side]
            print(names[0],side,c,len(z),"named right at 1.4:",sum(a>1.4*b for a,b,_ in z))
