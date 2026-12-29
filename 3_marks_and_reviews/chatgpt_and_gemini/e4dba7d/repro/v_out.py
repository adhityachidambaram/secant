import sys,glob,collections
from outage_checks import *
def runc(tag,base,changes,edit=None):
    d=mc.load(K/base); t=d['truth']; f=t['fault_on']
    if edit: edit(d,t)
    mc.CASES=OUT; name=f"{tag}__{base.replace('/','_')}"; mc.write(name,d,{},{}); p=OUT/name; (p/'expected.json').unlink()
    ch=[]
    for c in changes:
        c=dict(c); dt=c.pop('dt'); ch.append({**dict(type='deploy',service=t['node'],author='platform'),**c,'at':stamp(f+dt)})
    (p/'changes.json').write_text(json.dumps(dict(changes=ch)))
    with tempfile.TemporaryDirectory() as tmp:
        ev=read_any(p,Path(tmp)/'e'); a=court.investigate(ev)
    print(f"{tag:22s} {base[-28:]:28s} {t.get('kind')} -> {a['root']} {a['band']} | {'; '.join(c['summary'] for c in ch)}",flush=True); return a,t
part=sys.argv[1]; OUT=Path('/root/w/o4/v_'+part); shutil.rmtree(OUT,ignore_errors=True); OUT.mkdir()
B=[]
for q in sorted(glob.glob(str(K/'round4/base/*'))+glob.glob(str(K/'round3b/base/*'))+glob.glob(str(K/'round5/base/*'))):
    b=str(Path(q).relative_to(K)); t=json.loads((Path(q)/'truth.json').read_text())
    if t['node'] and t.get('kind') in ('bug','refuses','lock','wrong_key'): B.append((b,t['kind']))
print(len(B),B)
T=collections.Counter()
if part=='f1':
    LATE=dict(bug=['Handle payloads without a currency','Parse the currency field again','Accept price in cents'],refuses=['Raise the rate limit to 500 per second','Double the request limit','Remove the request limit'],
              lock=['Move sessions out of the database','Shorten the database lock timeout','Split the long database transaction'],wrong_key=['Rotate the outbound key','Grant the service read access','Use the new API key'])
    for b,k in B:
        for s in LATE[k]:
            for dt in (900,2400):
                a,_=runc(f'late +{dt//60}m',b,[dict(id='x',summary=s,dt=dt)]); T[dt,k,a['root']=='change:x' and a['band']]+=1
if part=='f1v':
    V=dict(bug=[('Handle payloads without a currency','price_field: currency','price_field: price_cents')],refuses=[('Update limits','max_requests_per_second: 5','max_requests_per_second: 500')],
           lock=[('Change session store','session_backend: sqlite','session_backend: redis')],wrong_key=[('Update key','outbound_key_id: k-2026-01','outbound_key_id: k-2024-07')])
    for b,k in B:
        for s,o,n in V[k]:
            for dt in (900,2400):
                a,_=runc(f'late values +{dt//60}m',b,[dict(id='x',summary=s,before=o,after=n,dt=dt)]); T['values',dt,k,a['root']=='change:x' and a['band']]+=1
        a,_=runc('fix +5m',b,[dict(id='x',summary=dict(bug='Fix KeyError when the currency field is missing',refuses='Roll back the rate limit',lock='Revert the session database change',wrong_key='Restore the key permission')[k],dt=300)]); T['fix+5m',k,a['root']=='change:x' and a['band']]+=1
if part=='f2':
    S=dict(bug='Format the currency as a string in the receipt',refuses='Raise the limit on requests per page',lock='Add an index to the database',wrong_key='Rename the key permission page')
    for b,k in B:
        for up,dt in (('Upgrade Python runtime',-60),('Upgrade Python runtime',-3*3600),('Bump base image to 3.12',-300),('Release 4.2.0',-300),('Refactor request handling',-300)):
            a,_=runc('rival '+up.split()[0]+str(dt),b,[dict(id='up',summary=up,dt=dt),dict(id='spec',summary=S[k],dt=-3000)]); T[up,dt,a['root'] if a['root'] and a['root'].startswith('change') else 'service',a['band']]+=1
if part=='echo':
    # harmless change whose new value happens to stand in the errors
    for b,k in B:
        d=mc.load(K/b); t=d['truth']; errs=[x.get('msg') or x.get('message') for x in d['logs'] if x['service']==t['node'] and x['level']=='ERROR'][:2]
        print('  errors:',errs)
        import re
        toks=[w for w in re.findall(r'[A-Za-z_]{4,}|\d{2,}',errs[0])] if errs else []
        num=next((w for w in toks if w.isdigit()),None); wd=toks[0] if toks else None
        for v in filter(None,(num,wd)):
            a,_=runc('echo '+v,b,[dict(id='h',summary='Show more items on the landing page',before='page_size: 7',after=f'page_size: {v}',dt=-3000),dict(id='up',summary='Upgrade Python runtime',dt=-60)]); T['num' if v.isdigit() else 'word',a['root']=='change:h' and a['band']]+=1
for k,v in sorted(T.items(),key=str): print(v,k)
