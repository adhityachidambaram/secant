"""Is anything happening? A few measures of how the start stands out against the system's own past, and small models over them, one whole system left out each time."""
import sys; sys.path.insert(0,'/tmp')
import glob, os, pickle, warnings
import numpy as np
warnings.filterwarnings("ignore")
F=("now","gap","now1","beats","mean gap","err","wait","cpu","mem","load","held","fail","news","missing","first fail","log stretches","log readings","log services")
def feats(r):
    med=r["med"].astype(float); sw=np.maximum(np.maximum(r["mad"],.05*abs(r["mid"])),1e-3*r["top"]+1e-9); L=np.log1p(np.minimum(np.nan_to_num(abs(med-r["mid"])/sw),50)); node=r["node"]; ns,ix=np.unique(node,return_inverse=True); c=np.bincount(ix); first=np.r_[0,np.cumsum(c)[:-1]]; M=len(L); K=M-1
    def excess(m): return L[m]-(np.delete(L,m,0).max(0) if K else 0)
    def top(d,w): o=np.lexsort((-d,ix)); return (np.add.reduceat(np.where(np.arange(len(d))-np.repeat(first,c)<w,d[o],0),first)/np.minimum(c,w)).max()
    E=[excess(m) for m in range(M)]; s3=[top(e,3) for e in E]; g=lambda v: v[0]-max(v[1:]) if K else 0
    k=r["kind"]; by=lambda *n: max([E[0][np.isin(k,n)].max() if np.isin(k,n).any() else 0,0])
    f=r["fail"]; past=[x for x in f[1:] if x==x]; fail=f[0]-max(past+[0]) if f[0]==f[0] else 0
    beats=(E[0]>.05).mean(); ex=(1/(K+1))
    return [s3[0],g(s3),top(E[0],1),np.log((beats+.02)/(ex+.02)),g([l.mean() for l in L]),by("err"),by("wait","tail"),by("cpu"),by("mem"),by("load"),by("held","again"),max(fail,0),r["news"],r["missing"],r["firstfail"],np.log(M),np.log(len(k)),np.log(len(ns))]
SRC=dict(teastore="Tea",petshop="Pet",social="Soc",hotel="Hot",dejavud="TT",rcaeval="RCA",live2="own",oldfinal="own",practice2="own",older="old",B="B",A1="A",A2="A",IT="IT")
def data(tag=""):
    R=[]
    for s,g in SRC.items():
        p=f"/root/data/od/calm_{s}{tag}.pkl"
        if os.path.exists(p):
            for r in pickle.load(open(p,"rb")): R.append((g if s!="rcaeval" else "RCA",s,r["name"],bool(r["right"]),feats(r)))
    return R
if __name__=="__main__":
    R=data(); pickle.dump(R,open("/root/data/od/whether.pkl","wb")); g=np.array([r[0] for r in R]); y=np.array([r[3] for r in R]); X=np.array([r[4] for r in R])
    print({k:(int(y[g==k].sum()),int((~y[g==k]).sum())) for k in np.unique(g)})
    from v import auc
    for j,f in enumerate(F): print(f.ljust(14)," ".join(f"{k} {auc(X[(g==k)&y,j],X[(g==k)&~y,j]):.2f}" for k in ("Tea","Pet","Hot","RCA","own","old","B")))
