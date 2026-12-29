import csv,json,re,statistics as st,sys
from collections import defaultdict,Counter
from pathlib import Path
R=next((Path.home()/'data/sealed2/pet').glob('*/dataset'))
part=lambda n: re.sub(r"(_AWS::.*|_client|_remote|_Database::.*)$","",n)
def rows(f):
    r=list(csv.reader(f.open())); h=list(zip(r[0],r[1],r[2]))[1:]
    return [(float(x[0]),{k:float(v) for k,v in zip(h,x[1:]) if v}) for x in r[4:]]
tot=defaultdict(Counter); detail=[]
for tr in sorted(p for p in R.iterdir() if p.is_dir()):
    calm=rows(tr/'noissue/metrics.csv')[-40:]
    for f in sorted(tr.glob('t*/issue_*/target.json')):
        t=json.loads(f.read_text()); node=t['root_cause']['node']; rs=rows(f.parent/'metrics.csv'); on=t['target']['timestamp']
        b=calm+[r for r in rs if r[0]+150<on]; a=[r for r in rs if r[0]+150>=on]
        score=defaultdict(dict)
        keys={k for _,c in b+a for k in c}
        for k in keys:
            n,m,s=k; x=[c[k] for _,c in b if k in c]; y=[c[k] for _,c in a if k in c]
            if len(x)<8 or not y: continue
            md=st.median(x); sw=max(1.4826*st.median([abs(v-md) for v in x]),0.05*abs(md),1e-4 if m=='latency' else 0.5)
            z=(st.median(y)-md)/sw
            if m=='availability': z=-z
            score[m+' '+s][n]=z
        line=[]
        for s in ('latency Average','latency p50','latency p90','latency p95','latency p99','availability Average'):
            if not score[s]: continue
            o=sorted(score[s],key=score[s].get,reverse=True); i=min((o.index(n) for n in o if part(n)==part(node)),default=99); z=max((score[s][n] for n in o if part(n)==part(node)),default=0)
            tot[node[:24],t['target']['metric']][s+(' 1st' if i==0 and z>3 else ' top3' if i<3 and z>3 else ' seen' if z>3 else ' unseen')]+=1; line.append(f'{s.split()[-1]}#{i+1} {z:.0f}')
        detail.append((node[:20],t['target']['metric'][:5],tr.name[:9],f.parent.name,line))
for d in sorted(detail): print(*d)
