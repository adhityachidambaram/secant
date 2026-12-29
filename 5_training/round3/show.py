import csv,json,sys,statistics as S
from pathlib import Path
for f in map(Path,sys.argv[1:]):
    t=json.loads((f/'truth.json').read_text()); r=list(csv.reader((f/'telemetry.csv').open())); h=r[0]; on=t['fault_on']
    print('\n##',f.name,t['node'],t['also'],t['faults'],'reg',t['system'].get('registry'),'hid',t['system'].get('hidden'),'restarts',t.get('restarts'))
    front=t['system']['names'][0]; callers=[a for a,c in t['system']['calls'].items() if any(x[0]==t['node'] for x in c)]
    for n in dict.fromkeys([front,*callers,t['node'],t['system'].get('registry')]):
        if not n: continue
        o=[]
        for m in('workload','error','latency-50','cpu','mem','throttled'):
            c=f'{n}_{m}'
            if c not in h: o.append(m+' none'); continue
            i=h.index(c); a=[float(x[i]) for x in r[1:] if x[i]!='' and float(x[0])<on]; b=[float(x[i]) for x in r[1:] if x[i]!='' and float(x[0])>=on+1]
            g=lambda v:'-' if not v else f'{S.mean(v):.3g}'; o.append(f'{m} {g(a)}>{g(b)}({len(b)})')
        print('  ',n,'; '.join(o))
