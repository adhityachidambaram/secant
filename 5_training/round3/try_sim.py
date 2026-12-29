import time,collections,random
import data, features, numpy as np
from simulate import outage
t=time.time(); os_=[outage(i) for i in range(150)]; a=time.time()-t
t=time.time(); rows=[features.table(o) for o in os_]; b=time.time()-t
print('sim',round(a/150,3),'table',round(b/150,3), 'spans',np.mean([len(o.spans) for o in os_]),'lines',np.mean([len(o.lines) for o in os_]),'services',np.mean([len(o.services) for o in os_]))
from secant_court.signs import weights
w=np.array(weights())
def top(r,s): 
    n=r['known']; return bool(n) and bool(r['y'][int(np.argmax(s[:n]))])
c=collections.defaultdict(lambda:[0,0,0])
for o,r in zip(os_,rows):
    if r['healthy']: c['healthy'][0]+=1; continue
    now=top(r,r['x'][:,:len(w)]@w) if r['speaks'] else bool(r['y'][0]) if r['known'] else False
    for k in (o.source,o.kind if '+' not in o.kind else 'two'): c[k][0]+=1; c[k][1]+=now; c[k][2]+=bool(len(r['y']) and r['y'][0])
print({k:v for k,v in sorted(c.items(),key=lambda x:-x[1][0])})
