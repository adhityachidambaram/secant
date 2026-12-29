import gzip,glob,os,re,json,yaml
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor
os.chdir(glob.glob('/root/data/sealed3/itbench/v0.2*')[0])
def one(s):
    act=[]
    for a in glob.glob(s+'/alerts/*.gz'):
        try: x=json.load(gzip.open(a))
        except Exception: continue
        x=x.get('data',{}).get('alerts',[]) if isinstance(x,dict) else x
        for e in x:
            l=e.get('labels',{}); n=l.get('namespace') or ''
            if n=='otel-demo' or l.get('alertname','').startswith('Request'): act.append(e['activeAt'][:19])
    lo,hi='9','0'; k=0
    for f in glob.glob(s+'/metrics/pod_*.gz'):
        with gzip.open(f,'rt') as g:
            next(g)
            for r in g:
                t=r.split('\t',2)[1][:19]
                if t<lo: lo=t
                if t>hi: hi=t
        k+=1
    y=yaml.safe_load(gzip.open(s+'/ground_truth.yaml.gz','rt'))
    root=[(g['id'],g['kind'],g.get('namespace'),g.get('filter')) for g in (y.get('groups') or (y.get('spec') or {}).get('groups') or []) if g.get('root_cause')]
    return s,lo,min(act) if act else None,hi,k,root,sorted({f.get('fault_mechanism','') for f in (y.get('fault') or []) if isinstance(f,dict)})
if __name__=='__main__':
    S=sorted(glob.glob('Scenario-*'),key=lambda x:int(x.split('-')[1]))[17:]
    f=lambda t: datetime.fromisoformat(t.replace(' ','T'))
    with ProcessPoolExecutor(3) as p:
        for s,lo,a,hi,k,root,m in p.map(one,S):
            print(s,bool(root),lo[11:],a and a[11:],hi[11:],'before',a and round((f(a)-f(lo)).total_seconds()/60,1),'after',a and round((f(hi)-f(a)).total_seconds()/60,1),k,flush=True)
