"""Small models for 'is anything happening?': learned on every system but one, scored on that one."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
import sys; sys.path.insert(0,'/tmp')
import json, pickle, numpy as np, warnings
from sklearn.ensemble import HistGradientBoostingClassifier as G
from sklearn.linear_model import LogisticRegression as LR
from sklearn.preprocessing import StandardScaler as SS
from sklearn.pipeline import make_pipeline
from whether import F, data
from v import RES, auc
warnings.filterwarnings("ignore")
R=data(); g=np.array([r[0] for r in R]); src=np.array([r[1] for r in R]); y=np.array([r[3] for r in R]); X=np.nan_to_num(np.array([r[4] for r in R])); name=[r[2] for r in R]
C={}
for s,f in RES.items(): C|={(s,x['case']):x for x in json.load(open(f))['cases']}
c=[C.get((s,n)) for s,n in zip(src,name)]
def weights(k):
    w=np.zeros(len(y))
    for a in np.unique(g[k]):
        for b in (0,1):
            m=k&(g==a)&(y==b)
            if m.any(): w[m]=min(1,m.sum()/40)/m.sum()
    return w/w[k].mean()
use=[F.index(f) for f in F if not f.startswith("log ")]
MODELS={"line":(use,lambda:make_pipeline(SS(),LR(C=.3))),"line+size":(list(range(len(F))),lambda:make_pipeline(SS(),LR(C=.3))),"trees":(use,lambda:G(max_iter=80,max_leaf_nodes=6,min_samples_leaf=20,learning_rate=.06,l2_regularization=5,random_state=0)),"now+gap":([0,1,11,12],lambda:make_pipeline(SS(),LR(C=1)))}
if __name__=="__main__":
    print({k:(int(y[g==k].sum()),int((~y[g==k]).sum())) for k in np.unique(g)})
    for m,(cols,make) in MODELS.items():
        print(m)
        for s in ("Tea","Pet","Hot","own","B","A","TT","RCA"):
            k=g!=s; t=~k; w=weights(k); M=make(); fit={("logisticregression__sample_weight" if hasattr(M,"steps") else "sample_weight"):w[k]}; M.fit(X[k][:,cols],y[k],**fit); p=M.predict_proba(X[t][:,cols])[:,1]; yt=y[t]; ct=[x for x,q in zip(c,t) if q]
            line=[]
            for th in (0,.1,.2,.3,.4,.5,.6,.7):
                z=[(pp>=th,x,yy) for pp,x,yy in zip(p,ct,yt) if x]
                line.append(f"{sum(a and x['right'] for a,x,h in z if h)}/{sum(a and x['named'] and not x['right'] for a,x,h in z if h)}/{sum(a and x['named'] for a,x,h in z if not h)}" if z else f"{(p[yt]>=th).mean():.2f}/{(p[~yt]>=th).mean() if (~yt).any() else 0:.2f}")
            print("  ",s.ljust(4),f"{auc(p[yt],p[~yt]):.2f}"," ".join(x.rjust(10) for x in line),flush=True)
