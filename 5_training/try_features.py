import pickle,time,random,collections
from pathlib import Path
import data,features,numpy as np
fs=sorted((Path.home()/'data/cache').glob('*.pkl')); print(len(fs))
r=random.Random(1); tot=collections.defaultdict(list)
for f in r.sample(fs,60):
    o=pickle.loads(f.read_bytes()); t=time.time(); x=features.table(o); a=time.time()-t
    tot[o.source].append(a); assert np.isfinite(x['x']).all()
    for _ in range(3):
        d,w=features.damage(o,r); y=features.table(d); assert np.isfinite(y['x']).all(),w
print({k:(len(v),round(sum(v)/len(v),3),round(max(v),2)) for k,v in tot.items()}, x['x'].shape)
