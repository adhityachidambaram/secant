import time,sys,collections as C
from simulate import outage
from features import table, COLUMNS
import numpy as np
t0=time.time(); k=C.Counter()
for seed in range(200000,200060):
    o=outage(seed); t=table(o); k[o.kind]+=1
    assert np.isfinite(t['x']).all(), seed
    if 'too small' in o.kind or 'killed' in o.kind:
        i=[t['nodes'].index(r) for r in o.right if r in t['nodes']]
        print(o.kind,len(t['nodes']),[ {c:round(float(t['x'][j][COLUMNS.index(c)]),2) for c in COLUMNS[-12:]} for j in i][:1])
print(time.time()-t0,k,len(COLUMNS))
