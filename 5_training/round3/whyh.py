import sys, numpy as np
from export import load
from judge import tables
from train import answers
from features import COLUMNS
rows=[t for t in tables("teastore","oldfinal",side="choose") if t["healthy"] and t["copy"]=="whole"]
net,f=load(sys.argv[1]); got=answers([net],rows,f["use"],f["mid"],f["scale"])
for t,(p,q) in zip(rows,got):
    i=int(np.argmax(p))
    if p[i]>q:
        z=(t["x"][i]-f["mid"])/f["scale"] if len(f["mid"])==len(COLUMNS) else 0
        top=np.argsort(-abs(z))[:9]; print(t["name"],t["nodes"][i],round(float(p[i]),2),round(q,2),[(COLUMNS[j],round(float(t["x"][i][j]),2)) for j in top])
