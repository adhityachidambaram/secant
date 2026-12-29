import pickle
from data import CACHE
import secant_court.paths as P
src=open(P.__file__).read()
i=src.index("def asks_again"); j=src.index("\ndef tells"); body=src[i:j].replace("out[n] = round(k / m, 2)","out[n] = (k,m,kb,mb)").replace("def asks_again","def counts")
ns=dict(P.__dict__); exec(body,ns)
for pat in ("teastore*","drawn*cache_stampede*"):
    for f in sorted(CACHE.glob(pat)):
        o=pickle.loads(f.read_bytes()); a=ns["counts"](o.spans,o.since)
        if a: print(pat[:6],"healthy" if not o.right else "",a,"right" if list(a)==o.right else "")
