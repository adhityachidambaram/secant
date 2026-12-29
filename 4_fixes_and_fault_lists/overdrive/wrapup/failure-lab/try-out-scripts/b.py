import sys,time,json,shutil; sys.path.insert(0,'/root/lab')
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from lab.build import *; from lab.score import *
from collections import Counter
out,truth=Path('/tmp/c/evidence'),Path('/tmp/c/truth'); shutil.rmtree('/tmp/c',ignore_errors=True)
jobs=[(f,k,1) for f,sh in (('A',A),('B',B),('D',D),('H',HEALTHY)) for k in sh]
def mk(j):
    try: return make(j[0],j[1],j[2],out,truth)
    except Exception as e:
        import traceback; return j[1]+traceback.format_exc()[-600:]
if __name__=='__main__':
    t=time.time()
    with ProcessPoolExecutor(4) as ex: ts=list(ex.map(mk,jobs))
    print('make',time.time()-t)
    for j,x in zip(jobs,ts):
        if not isinstance(x,dict): print('NOT MADE',j,x)
    ts=[x for x in ts if isinstance(x,dict)]
    print('leaks',[ (x['kind'],x['leak_check']) for x in ts if x['leak_check']]); print('unfair',[(x['kind'],{k:v for k,v in x['fair'].items() if not v}) for x in ts if not x['solvable']])
    R={}
    for v in ('main','r7'):
        t=time.time()
        with ProcessPoolExecutor(4) as ex: R[v]=list(ex.map(answer,[(f'/root/work/{v}',str(out/x['id'])) for x in ts]))
        print(v,time.time()-t,max(a['seconds'] for a in R[v]))
    for i,x in enumerate(ts):
        ms=[mark(x,R[v][i]) for v in R]
        print(x['family'],x['kind'][:44].ljust(44),[c['node'] for c in x['causes']][:3],'|',' || '.join(f"{m['result']}({m['root']},{'S' if m['sure'] else 'u'}) {m.get('note') or ''}" for m in ms))
    for v in R: print(v,Counter(mark(x,a)['result'] for x,a in zip(ts,R[v])))
