import json,csv,sys
from pathlib import Path
for d in sorted(Path(sys.argv[1]).iterdir()):
    t=json.loads((d/'truth.json').read_text()); rows=list(csv.DictReader(open(d/'telemetry.csv')))
    on=t['fault_on']; front=t['system']['names'][0]; n=t['node'] or front
    f=lambda c,a:[float(r[c]) for r in rows if (float(r['time'])>=on)==a and r.get(c)]
    m=lambda x: round(sum(x)/len(x),4) if x else None
    print(d.name,len(t['system']['names']),t['faults'][:1],{k:(m(f(f'{n}_{k}',False)),m(f(f'{n}_{k}',True))) for k in('latency-50','error','cpu','workload')}, 'front err',m(f(front+'_error',False)),m(f(front+'_error',True)))
