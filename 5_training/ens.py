"""Marks ensembles of the seeds of one shape. python ens.py name name ..."""
import sys, numpy as np
from export import load, fit_answers, heated
from judge import *
from train import answers, give_prior, RUNS
import json
rows=tables("own","rcaeval",side="choose"); w=np.array(json.loads((Path.home()/"data/refit.json").read_text()))
def show(n,got):
    o=mark(rows,got); g=lambda k,c,what="right": np.mean(o[k,c][what]); f=lambda k,what="right": f"{g(k,'whole',what):.3f}/{np.mean([g(k,c,what) for c in ('damaged','thin 0.5','thin 0.25','thin 0.1') if (k,c) in o]):.3f}"
    print(f"{n:16} score {score(o):.4f} first {score(o,'first'):.4f} | new {f('new kinds')} known {f('known kinds')} TT {f('train ticket')} kit {f('kit')} healthy {f('healthy')} calmTT {f('calm ticket')}")
show("today-refit",[by_weights(t,w) for t in rows]); show("today-shipped",[by_weights(t,TODAY) for t in rows])
give_prior(rows,w)
for name in sys.argv[1:]:
    got=[]
    for f in sorted(RUNS.glob(f"{name}_[0-9]*.npz")):
        if "both" in f.name: continue
        n,d=load(f.stem); a=answers([n],rows,d["use"],d["mid"],d["scale"]); got.append(a); show(f.stem,a)
    if len(got)>1:
        m=[(np.mean([g[i][0] for g in got],0),float(np.mean([g[i][1] for g in got]))) for i in range(len(rows))]; show(name+" all",m)
        s=fit_answers(rows,m); print("     ",s, round(score(mark(rows,heated(m,s["heat"]),s["names_from"])),4))
