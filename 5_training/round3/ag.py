import pickle, collections as C
from data import CACHE
from secant_court.paths import asks_again
import glob
k=C.defaultdict(list)
for pat in ("teastore*quiet*","teastore*","drawn*cache_stampede*","drawn*connection_churn*","drawn*nothing*","drawn*busy*","oldfinal*nothing*","oldfinal*busy*"):
    for f in sorted(CACHE.glob(pat))[:45]:
        if pat=="teastore*" and "quiet" in f.name: continue
        o=pickle.loads(f.read_bytes()); a=asks_again(o.spans,o.since); k[pat].append((a,o.right))
for p,v in k.items(): print(p,len(v),"fires",sum(bool(a) for a,_ in v),"right alone",sum(len(a)==1 and list(a)==r for a,r in v),[(list(a.items()),r) for a,r in v if a][:6])
