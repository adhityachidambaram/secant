"""The bar for 'something is happening', with Secant's own belief beside how the start stands out; one system left out each time. Whole and thinned evidence."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS","1")
import sys, numpy as np, warnings; sys.path.insert(0,'/tmp'); warnings.filterwarnings("ignore")
from math import log
import af
from af import load, points_score
from sklearn.linear_model import LogisticRegression as LR
from sklearn.preprocessing import StandardScaler as SS
from sklearn.pipeline import make_pipeline
from whether import F
R=[t for t in load() if "empty" not in t]
def x(t):
    p=np.sort(t["p"])[::-1]; return np.r_[np.nan_to_num(t["start"][:15]),p[0],p[0]-(p[1] if len(p)>1 else 0),min(t["rises"],6),float(t["speaks"])]
N=[*F[:15],"belief","lead","rise","speaks"]
X=np.array([x(t) for t in R]); y=np.array([not t["healthy"] for t in R]); g=np.array([t["sys"] for t in R]); c=np.array([t["cond"] for t in R]); src=np.array([t["source"] for t in R]); named=np.array([t["names"] for t in R]); right=np.array([bool(t["y"][int(np.argmax(points_score(t)))]) for t in R])
SETS={"start only":list(range(15)),"start+belief":list(range(19)),"belief only":[15,16,17,18],"few":[N.index(k) for k in ("now","gap","fail","news","belief","rise")],"now+belief":[0,1,2,15,17]}
def fit(k,cols,C=.3):
    w=np.zeros(len(y))
    for s in np.unique(g[k]):
        for b in (0,1):
            m=k&(g==s)&(y==b)
            if m.any(): w[m]=min(1,m.sum()/150)/m.sum()*(2*(c[m]=="whole")+1)
    M=make_pipeline(SS(),LR(C=C)); M.fit(X[k][:,cols],y[k],logisticregression__sample_weight=w[k]/w[k].mean()); return M
if __name__=="__main__":
    S=[s for s in ("Tea","Pet","Soc","Hot","TT","Bank","Net","OB","SS","own") if (g==s).any()]
    for name,cols in SETS.items():
        print(name)
        for cond in ("whole","mcar25"):
            for s in S:
                k=(g!=s)&(src!="live2"); M=fit(k,cols); t=(g==s)&(c==cond)&~np.isin(src,("oldfinal","practice2")); p=M.predict_proba(X[t][:,cols])[:,1]; r,nm,yy=right[t],named[t],y[t]
                print("  ",cond.ljust(6),s.ljust(5),"  ".join(f"{b}: {(r&nm&yy&(p>=b)).sum()}/{(~r&nm&yy&(p>=b)).sum()}/{(nm&~yy&(p>=b)).sum()}" for b in (0,.1,.2,.3,.4,.5)),flush=True)
    M=fit(src!="live2",SETS["few"]); print({N[j]:round(float(v),2) for j,v in zip(SETS["few"],M[-1].coef_[0])})
