"""A harmless change made minutes after the trouble began. The errors go on as before; only the lines written after the change carry its new value."""
from v_out import runc,B; import collections
from datetime import datetime
T=collections.Counter()
def later(txt,dt,old=''):
    def f(d,t):
        n=0
        for x in d['logs']:
            k='message' if 'message' in x else 'msg'
            if x['service']==t['node'] and x['level']=='ERROR':
                ts=x.get('ts') or x.get('time') or x.get('timestamp') or x.get('at')
                at=ts if isinstance(ts,(int,float)) else datetime.fromisoformat(str(ts).replace('Z','+00:00')).timestamp()
                x[k]+=(' at '+txt if at>=t['fault_on']+dt else ' at '+old if old else ''); n+=1
        f.n=n
    return f
G=dict(bug='Parse the currency field again',refuses='Lower the rate limit for too many requests',lock='Move sessions to the database')
for b,k in (B if __name__=="__main__" else []):
    if k not in G: continue
    for dt in (120,300,540):
        h=dict(id='h',summary='Move the orders page to the new route',before='route: /v1/orders',after='route: /v2/orders',dt=dt)
        for tag,ch in (('alone',[h]),('beside the guilty one',[dict(id='g',summary=G[k],dt=-300),h])):
            a,t=runc(f'+{dt}s {tag}',b,ch,edit=later('/v2/orders',dt,'/v1/orders')); r=a['root'] or ''
            T[tag,dt,'LATER CHANGE' if r=='change:h' else 'guilty' if r=='change:g' else 'service',a['band']]+=1
for x,n in sorted(T.items(),key=str): print('T',n,x)
