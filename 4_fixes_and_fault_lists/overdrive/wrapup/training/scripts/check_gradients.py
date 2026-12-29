import sys; sys.path.insert(0,'/root/work/nn')
import numpy as np, nets, af
nets.F=af.F=np.float64
from nets import *
r=np.random.default_rng(0); made=[]; C=af.CH*(af.BACK+af.ON)
for i in range(4):
    n=int(r.integers(2,6)); y=np.zeros(n,bool); y[0]=i!=2
    made.append(dict(nodes=list(range(n)),x=r.standard_normal((n,C)),y=y,healthy=i==2,edges=np.array([(a,c) for a in range(n) for c in range(a+1,n) if r.random()<.6],int).reshape(-1,2)))
b=nets.Batch(made,np.arange(C),np.zeros(C),np.ones(C)); b.x=b.x.astype(float)
for rounds in (0,2):
    net=af.Seq(af.CH,6,rounds,1); 
    for t in net.w.values(): t.v=t.v.astype(float)
    nets.backward(net.loss(b)); worst=0
    for k,t in net.w.items():
        flat,g=t.v.reshape(-1),t.g.reshape(-1) if t.g is not None else np.zeros(t.v.size)
        for j in r.integers(0,len(flat),5):
            o=flat[j]; flat[j]=o+1e-5; u=float(net.loss(b).v); flat[j]=o-1e-5; d=float(net.loss(b).v); flat[j]=o; worst=max(worst,abs((u-d)/2e-5-g[j]))
    print(rounds,'largest difference',worst)
