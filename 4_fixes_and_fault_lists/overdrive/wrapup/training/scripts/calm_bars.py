import sys; sys.path.insert(0,'/tmp')
from v import *
T=load()
import glob
extra=pickle.load(open(D+'od/calm_older.pkl','rb')); rca=pickle.load(open(D+'od/calm_rcaeval.pkl','rb'))
def sc(r,mode,w=3,fl=.05):
    med=r["med"].astype(float); mid=r["mid"]
    if mode=="newest" and len(med)>3: med=med[:1+max(2,(len(med)-1)//2)]
    if mode=="drop oldest" and len(med)>3: med=med[:-1]
    sw=np.maximum(np.maximum(r["mad"],fl*abs(mid)),1e-3*r["top"]+1e-9); L=np.log1p(np.minimum(np.nan_to_num(abs(med-mid)/sw),50)); node=r["node"]; ns,ix=np.unique(node,return_inverse=True); K=len(L)-1
    ref=np.sort(L[1:],0)[-2] if mode=="second" and K>=3 else L[1:].max(0) if K else 0*L[0]
    d=L[0]-ref; order=np.lexsort((-d,ix)); c=np.bincount(ix); first=np.r_[0,np.cumsum(c)[:-1]]; return (np.add.reduceat(np.where(np.arange(len(d))-np.repeat(first,c)<w,d[order],0),first)/np.minimum(c,w)).max()
def by(r):
    f=r['fail']; past=[x for x in f[1:] if x==x]; return (f[0]==f[0] and f[0]-max(past+[0])>.02) or r['news']>0
for mode in ("max","second","newest","drop oldest"):
    print(mode)
    for s,v in T.items():
        u=[sc(r,mode) for c,r in v]; b=[by(r) for c,r in v]
        print('  ',s.ljust(9),"  ".join(f"{t}: {sum((x>=t or k) and c['right'] and not c['healthy'] for x,k,(c,r) in zip(u,b,v))}/{sum((x>=t or k) and c['named'] and not c['right'] and not c['healthy'] for x,k,(c,r) in zip(u,b,v))}/{sum((x>=t or k) and c['named'] and c['healthy'] for x,k,(c,r) in zip(u,b,v))}" for t in (-9,.2,.3,.4,.5,.6,.75,1,1.3)))
    for nm,q in (("older",extra),("rcaeval",rca)):
        u=np.array([sc(r,mode) for r in q]); b=np.array([bool(by(r)) for r in q]); h=np.array([not r['right'] for r in q]); print('  ',nm.ljust(9),"  ".join(f"{t}: {((u>=t)|b)[~h].mean():.3f}/{((u>=t)|b)[h].mean():.3f}" for t in (.2,.3,.4,.5,.6,.75,1,1.3)))
