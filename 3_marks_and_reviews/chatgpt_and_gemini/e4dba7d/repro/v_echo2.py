from v_out import runc,B,T  # part f0: no other work
S=dict(bug=('Format the currency as a string in the receipt','receipt.line = str(total)','receipt.line = f"{total} {currency}"'),
       refuses=('Raise the limit on requests per page','page_size = 20','page_size = 50  # requests shown per page'),
       lock=('Add an index to the database','','CREATE INDEX ix_day ON database.orders (day)'),
       wrong_key=('Rename the key permission page','title: Keys','title: Key permission'))
S2=dict(bug=('Sort the list on the landing page','items = load()','items = sorted(load(), key=index)'),
       refuses=('Show how many orders are open','badge: off','badge: many'),
       lock=('Read the banner from the shop database','banner: file','banner: database'),
       wrong_key=('Rename the key permission page','title: Keys','title: Key permission'))
import collections
for b,k in B:
    for n,Q in (('F2 pair',S),('everyday',S2)):
        s,o,a_=Q[k]
        for up in (True,False):
            ch=[dict(id='spec',summary=s,before=o,after=a_,dt=-3000)]+([dict(id='up',summary='Upgrade Python runtime',dt=-60)] if up else [])
            a,_=runc(n+(' +upgrade' if up else ' alone'),b,ch); T[n,up,k,(a['root'] or '')[:11] if (a['root'] or '')[:6]=='change' else 'service',a['band']]+=1
            if a['root']=='change:spec' and up: print('      why:',str(a.get('mechanism') or a.get('why') or [x for x in a.get('open_reasons',[])][:1])[:300])
for k,v in sorted(T.items(),key=str): print(v,k)
