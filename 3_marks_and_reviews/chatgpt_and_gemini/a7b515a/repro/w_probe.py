"""New rules of round 7, pushed: (a) a harmless change seconds after the start; (b) a caller's wrong key while the refusing server has a harmless change whose title has a new access word."""
from v_out import runc,B; from v_ext2 import later; import collections,json
from pathlib import Path
from outage_checks import mc,K
T=collections.Counter()
def who(a,t,srv=None):
    r=a['root'] or 'nothing'
    return 'HARMLESS CHANGE' if r=='change:h' else 'caller (right)' if r=='service:'+t['node'] else 'server' if srv and r=='service:'+srv else r
for b,k in B:
    if k!='wrong_key':
        for dt in (5,20,60):
            a,t=runc(f'+{dt}s',b,[dict(id='h',summary='Move the orders page to the new route',before='route: /v1/orders',after='route: /v2/orders',dt=dt)],edit=later('/v2/orders',dt,'/v1/orders')); T['a later change',dt,who(a,t),a['band']]+=1
    else:
        d=mc.load(K/b); t=d['truth']; print({x:y for x,y in t.items() if x!='explain'})
        for s in sorted({x['service'] for x in d['logs']}):
            m=[x.get('message') or x.get('msg') for x in d['logs'] if x['service']==s and x['level']=='ERROR']; print('  ',s,len(m),m[:1])
for x,n in sorted(T.items(),key=str): print('T',n,x)
