import sys,time,shutil,traceback; sys.path.insert(0,'/root/lab')
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from lab import ware; from lab.score import *
from collections import Counter
out,truth=Path('/tmp/w/evidence'),Path('/tmp/w/truth'); shutil.rmtree('/tmp/w',ignore_errors=True)
jobs=[(f,k,s) for s in (1,2) for f,sh in (('A',ware.W),('B',ware.WM),('D',ware.WD),('H',ware.WH)) for k in sh]
def mk(j):
    try: return ware.make(j[0],j[1],j[2],out,truth)
    except Exception: return j[1]+traceback.format_exc()[-500:]
if __name__=='__main__':
    t=time.time()
    with ProcessPoolExecutor(4) as ex: ts=list(ex.map(mk,jobs))
    print('make',time.time()-t)
    for j,x in zip(jobs,ts):
        if not isinstance(x,dict): print('NOT MADE',j,x)
    ts=[x for x in ts if isinstance(x,dict)]
    R={}
    for v in ('main','r7'):
        t=time.time()
        with ProcessPoolExecutor(4) as ex: R[v]=list(ex.map(answer,[(f'/root/work/{v}',str(out/x['id'])) for x in ts]))
        print(v,time.time()-t,max(a['seconds'] for a in R[v]))
    for i,x in sorted(enumerate(ts),key=lambda z:(z[1]['family'],z[1]['kind'])):
        print(x['family'],x['kind'][:40].ljust(40),x['gap'],[c.get('change') or c['node'] for c in x['causes']][:3],'|',' || '.join(f"{m['result']}({m['root']},{'S' if m['sure'] else 'u'},{R[v][i]['verdict']}) {m.get('note') or ''}" for v in R for m in [mark(x,R[v][i])]))
    for v in R: print(v,Counter(mark(x,a)['result'] for x,a in zip(ts,R[v])), [a.get('error') for a in R[v] if a.get('error')][:3])
