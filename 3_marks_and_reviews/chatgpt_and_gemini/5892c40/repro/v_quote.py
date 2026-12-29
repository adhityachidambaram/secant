"""S1's last doors: a quoted plain word, an id or path, or a number with its unit, that the errors also hold."""
from v_out import runc,B; from v_num import say; import collections
T=collections.Counter()
G=dict(bug='Parse the currency field again',refuses='Lower the rate limit for too many requests',lock='Move sessions to the database')
H=[('quoted word',dict(bug=("heading = 'price'","heading = 'currency'"),refuses=("note = 'few requests'","note = 'too many requests'"),lock=("source = 'file'","source = 'database'")),''),
   ('id',{k:('badge: orders_2025','badge: orders_2026') for k in G},' while reading orders_2026'),
   ('host',{k:('logo: cdn-1.shop.net','logo: cdn-2.shop.net') for k in G},' (peer cdn-2.shop.net)'),
   ('30 s wait',{k:('slide_seconds: 10','slide_seconds: 30') for k in G},' after waiting 30 seconds'),
   ('line 500',{k:('max_items: 200','max_items: 500') for k in G},', line 500, items')]
for b,k in B:
    if k not in G: continue
    for tag,V,m in H:
        o,n=V[k]; h=dict(id='h',summary='Change the landing page',before=o,after=n,dt=-3000)
        for w,ch in (('alone',[h]),('beside guilty',[dict(id='g',summary=G[k],dt=-300),h]),('beside upgrade',[h,dict(id='up',summary='Upgrade Python runtime',dt=-60)])):
            a,_=runc(f'{tag} {w}',b,ch,edit=say(m) if m else None); r=a['root'] or ''; T[tag,w,'HARMLESS' if r=='change:h' else 'guilty' if r=='change:g' else 'service',a['band']]+=1
for k,v in sorted(T.items(),key=str): print('T',v,k)
