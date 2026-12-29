import json,pickle,numpy as np,itertools
D='/root/data/'
RES=dict(teastore=D+'r3/v3/Tea.json',petshop=D+'r3/v3/Pet.json',social=D+'r3/v3/Soc.json',hotel=D+'r3/v3/Hot.json',dejavud=D+'r3/v3/TkD.json',live2=D+'r3/v3/own2.json',B=D+'final3/results/B_fix.json',A1=D+'final3/results/A1_fix.json',A2=D+'final3/results/A2_fix.json')
def load():
    T={}
    for s,f in RES.items():
        c={x['case']:x for x in json.load(open(f))['cases']}
        try: T[s]=[(c[r['name']],r) for r in pickle.load(open(D+f'od/calm_{s}.pkl','rb')) if r['name'] in c]
        except Exception as e: print(s,e)
    return T
def score(r,cap=50,w=3,own=True,floor=.05):
    med=r["med"].astype(float); sw=np.maximum(np.maximum(r["mad"],floor*abs(r["mid"])),1e-3*r["top"]+1e-9)
    L=np.log1p(np.minimum(np.nan_to_num(abs(med-r["mid"])/sw),cap)); node=r["node"]; ns,ix=np.unique(node,return_inverse=True); M=len(L); out=[]
    for m in range(M):
        d=L[m]
        if own and M>1: d=d-np.maximum(np.delete(L,m,0).max(0),np.log1p(3)*0)
        order=np.lexsort((-d,ix)); c=np.bincount(ix); first=np.r_[0,np.cumsum(c)[:-1]]; pos=np.arange(len(d))-np.repeat(first,c)
        s=np.add.reduceat(np.where(pos<w,d[order],0),first)/np.minimum(c,w); out.append(s.max())
    return np.array(out)
def auc(a,b): a,b=np.array(a),np.array(b); return ((a[:,None]>b[None]).mean()+.5*(a[:,None]==b[None]).mean()) if len(a) and len(b) else float('nan')
if __name__=="__main__":
    T=load()
    for cap,w,own,fl in ((50,3,True,.05),(50,3,False,.05),(20,3,True,.05),(300,1,True,.05),(50,5,False,.05),(50,3,True,.15),(50,3,False,.15)):
        print(cap,w,own,fl)
        for s,v in T.items():
            u=[score(r,cap,w,own,fl) for c,r in v]; h=np.array([c['healthy'] for c,r in v]); g=np.array([x[0]-max(x[1:]) if len(x)>1 else 9 for x in u])
            print('  ',s.ljust(9),f"auc {auc(g[~h],g[h]):.2f} now alone {auc([x[0] for x,q in zip(u,h) if not q],[x[0] for x,q in zip(u,h) if q]):.2f}",' keep right/calm:',"  ".join(f"{t}: {sum((x>=t) and c['right'] and not c['healthy'] for x,(c,r) in zip(g,v))}/{sum((x>=t) and c['named'] and c['healthy'] for x,(c,r) in zip(g,v))}" for t in (-9,-.5,-.25,-.1,0,.1,.25,.5)))
