"""The guilty change (its title says what it did) beside a harmless one whose new number also stands in the errors."""
from v_num import say; from v_out import runc,B; import collections
T=collections.Counter()
G=dict(bug='Parse the currency field again',refuses='Lower the rate limit for too many requests',lock='Move sessions to the database')
for b,k in B:
    if k not in G: continue
    for tag,m in (('no number',''),('number',' (status 500)')):
        a,_=runc('guilty+chance '+tag,b,[dict(id='g',summary=G[k],dt=-300),dict(id='h',summary='Show more items on the landing page',before='max_items: 200',after='max_items: 500',dt=-3000)],edit=say(m)); T[tag,k,a['root'][:8],a['band']]+=1
for k,v in sorted(T.items(),key=str): print('T',v,k)
