"""Why the later change is named: which rule picked it, and other harmless later changes (no value in the errors at all)."""
from v_out import runc,B; from v_ext2 import later; import collections
T=collections.Counter()
if __name__=='__main__':
    H=[('no value in errors',dict(summary='Move the orders page to the new route',before='route: /v1/orders',after='route: /v2/orders'),None),
       ('title only',dict(summary='Update the landing page banner'),None),
       ('value after change',dict(summary='Update the landing page banner',before='build: web-411',after='build: web-412'),('web-412','web-411'))]
    for b,k in B:
        if k=='wrong_key': continue
        for tag,c,v in H:
            a,t=runc(tag,b,[dict(c,id='h',dt=300)],edit=later(v[0],300,v[1]) if v else None); r=a['root'] or ''
            T[tag,k,'LATER CHANGE' if r=='change:h' else 'service',a['band']]+=1
            if r=='change:h' and T[tag,k,'LATER CHANGE',a['band']]==1: print('   why:',[x for x in a.get('why','').split('. ')][:2], [c for c in (a.get('confidence_caps') or [])][:2])
    for x,n in sorted(T.items(),key=str): print('T',n,x)
