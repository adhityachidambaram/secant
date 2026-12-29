"""A caller's key is wrong. The service that rightly refuses it also had a harmless change whose title holds one of the new access words."""
from v_out import runc,B; from outage_checks import mc,K; import collections
T=collections.Counter(); S={}
for b,k in B:
    if k!='wrong_key': continue
    d=mc.load(K/b); node=d['truth']['node']
    srv=next(s for s in sorted({x['service'] for x in d['logs']}) if any((x.get('message') or x.get('msg'))=='permission denied for this key' and x['service']==s for x in d['logs']))
    for tag,ch in (('no change',[]),('retention policy',[dict(summary='Update the log retention policy to 30 days')]),('restrict page',[dict(summary='Restrict the report page to 50 rows')]),('grant badge',[dict(summary='Show the grant badge on the profile page')]),
                   ('title only: show 20 items',[dict(summary='Show 20 items on the landing page')]),('+ key rotated at the caller',[dict(summary='Update the log retention policy to 30 days'),dict(summary='Rotate the outbound key',service=node,id='g')])):
        for dt in (-300,-3*3600):
            cs=[dict(dict(id='h',service=srv,dt=dt),**c) for c in ch]
            a,t=runc(tag,b,cs); r=a['root'] or 'nothing'
            T[tag,dt,'HARMLESS CHANGE' if r=='change:h' else 'caller (right)' if r=='service:'+node else 'guilty (right)' if r=='change:g' else 'server' if r=='service:'+srv else r,a['band']]+=1
for x,n in sorted(T.items(),key=str): print('T',n,x)
