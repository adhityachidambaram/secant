"""Report 9: the guilty change beside a second change that could have done it, or beside an unclear release, both farther from the start."""
from v_out import runc, B
import collections
T = collections.Counter()
G = dict(bug='Parse the price field as a float', refuses='Lower the rate limit for incoming requests', lock='Move the session store to a database with a single writer', wrong_key='Rotate the API key used to call other services')
H = dict(bug='Change how the price field is read in exports', refuses='Raise the request limit for the admin pages', lock='Add a database index on the sessions table', wrong_key='Change the key used by the nightly export')
for b, k in B:
    if k not in G: continue
    for tag, other in (("release", dict(id='h', summary='Release 4.2.0', dt=-1800)), ("fits too", dict(id='h', summary=H[k], dt=-3000))):
        a, _ = runc('two ' + tag, b, [dict(id='g', summary=G[k], dt=-300), other])
        T[tag, k, (a['root'] or '')[:8], a['band']] += 1
for k, v in sorted(T.items(), key=str): print('T', v, k)
