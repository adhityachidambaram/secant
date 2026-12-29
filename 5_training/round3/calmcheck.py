import csv,json,sys
from pathlib import Path
bad=[]
for f in sorted(Path(sys.argv[1]).iterdir()):
    t=json.loads((f/'truth.json').read_text()); r=list(csv.reader((f/'telemetry.csv').open())); c=t['system']['names'][0]+'_latency-90'; i=r[0].index(c)
    v=[float(x[i]) for x in r[1:] if x[i] and float(x[0])<t['fault_on']]
    if max(v)>0.6 or t['samples']<43: bad.append((f.name,round(max(v),2),t['samples']))
print(len(list(Path(sys.argv[1]).iterdir())),'recorded; disturbed before any fault:',bad)
