import sys; sys.path.insert(0,'/root/lab')
import time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from lab.build import *; from lab.score import *
import shutil
out,truth=Path('/tmp/h/evidence'),Path('/tmp/h/truth')
def go(j):
    t=time.time(); f,k,sd=j; x=make(f,k,sd,out,truth)
    if not x: return (k,sd,'none',round(time.time()-t,1))
    a=mark(x,answer(('/root/work/r7',str(out/x['id']))))
    e=out/(x['id']); b=Path('/tmp/h/nochg')/x['id']; shutil.copytree(e,b,dirs_exist_ok=True); (b/'changes.json').unlink()
    return (k,sd,x['attempt'],x['interaction_proof'],x['affected'],x['solvable'],a['result'],a['root'],round(time.time()-t,1)),x,str(b)
def m(j): return mark(j[0],answer(('/root/work/main',j[1])))
if __name__=='__main__':
    J=[(f,k,s) for s in (5,6) for f,k in [('H',k) for k in HEALTHY]+[('B',k) for k in B if 'harmless' in k]+[('A','disk_full'),('A','deployment_regression'),('A','memory_leak')]]
    with ProcessPoolExecutor(4) as ex:
        r=list(ex.map(go,J))
    ok=[x for x in r if len(x)==3]
    with ProcessPoolExecutor(4) as ex: mm=list(ex.map(m,[(x[1],x[2]) for x in ok]))
    for x,q in zip(ok,mm): print(x[0],'| main without the change list:',q['result'],q['root'])
    print([x for x in r if len(x)!=3])
