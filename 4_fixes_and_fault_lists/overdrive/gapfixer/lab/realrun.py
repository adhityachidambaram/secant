"""Recorded outages of real systems, as folders of telemetry.csv, traces.jsonl, logs.jsonl. python realrun.py <code> <folder> <out.json>; SECANT_POINTS=on|off"""
import sys, json, tempfile, shutil
from pathlib import Path
from collections import defaultdict, Counter
from concurrent.futures import ProcessPoolExecutor
CODE=sys.argv[1]; sys.path.insert(0, CODE)
from datetime import datetime, timezone
iso=lambda t: datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
def one(f):
    from secant_court.court import investigate
    from secant_court import where
    if not hasattr(where,'_o'):
        where._o=where._listen
        def look(case,_l=where.look):
            r=_l(case); where._last=[(s.target,s.verdict) for s in case.suspects.values() if s.id.startswith('service:')][:4]; return r
        where.look=look
        import secant_court.court as C
        for n,v in list(vars(C).items()):
            if v is not None and getattr(v,'__name__','')=='look' : setattr(C,n,look)
    t=json.loads((f/'truth.json').read_text()); d=Path(tempfile.mkdtemp())/'e'; d.mkdir()
    for n in ('telemetry.csv','traces.jsonl','logs.jsonl'):
        if (f/n).exists() and (f/n).stat().st_size: shutil.copy(f/n,d/n)
    if (d/'logs.jsonl').exists():
        L=[json.loads(x) for x in (d/'logs.jsonl').read_text().splitlines() if x.strip()]
        (d/'logs.jsonl').write_text('\n'.join(json.dumps(dict(ts=x.get('ts') or iso(x['time']),node=x.get('node') or x.get('service'),level=x.get('level',''),msg=x.get('msg') or x.get('message') or x.get('text') or '',**({'count':x['count']} if 'count' in x else {}))) for x in L))
    names=t.get('system',{}).get('names') or ['front']; on=t['fault_on']
    (d/'alert.json').write_text(json.dumps(dict(id=f.name,day=iso(on)[:10],fired_at=iso(on),started_at=iso(on),node=names[0],kind='service',severity='HIGH')))
    for n,v in (('jobs',{}),('runs',[]),('changes',[]),('metrics',{}),('ledger',{}),('sql',{}),('past_incidents',[])): (d/f'{n}.json').write_text(json.dumps(v))
    want=set((t.get('expect') or {}).get('services') or ([t['node']] if t.get('node') else []))
    try: p=investigate(d)
    except Exception as e: return f.name,sorted(want),f'error {type(e).__name__} {e}'[:120],None,None
    finally: shutil.rmtree(d.parent)
    return f.name,sorted(want),(p['root'] or '').partition(':')[2],p['band'],getattr(where,'_last',None)
if __name__=='__main__':
    fs=[f for f in sorted(Path(sys.argv[2]).iterdir()) if (f/'truth.json').exists()]
    with ProcessPoolExecutor(4) as ex: got=list(ex.map(one,fs,chunksize=4))
    json.dump(got,open(sys.argv[3],'w')); g=defaultdict(list)
    for x in got: g[x[0].split('_')[0] if not x[0][1:2].isdigit() else 'live'].append(x)
    for k,v in sorted(g.items()):
        s=[x for x in v if x[1]]; q=[x for x in v if not x[1]]
        print(k,'outages',sum(x[2] in x[1] for x in s),'of',len(s),'| quiet blamed',sum(bool(x[2]) for x in q),'of',len(q),'| sure and wrong',sum(x[2] not in x[1] and bool(x[2]) and x[3] not in('LOW',None) for x in v),'| nobody',sum(not x[2] for x in s),'| first in the list is right among nobody',sum(bool(x[4]) and x[4][0][0] in x[1] for x in s if not x[2]),'| errors',[x[2] for x in v if str(x[2]).startswith('error')][:1])
