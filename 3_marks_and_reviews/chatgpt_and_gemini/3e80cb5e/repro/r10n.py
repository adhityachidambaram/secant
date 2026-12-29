"""The same checks in Secant's own format, with a data copy. python r10n.py REPO"""
import sys,os,json,shutil,random
R=sys.argv[1]; sys.path.insert(0,R)
import duckdb
from secant_court import court
D='/root/w/t10n/'; days=[f'2026-12-{d:02d}' for d in range(12,22)]; T=days[-1]; rnd=random.Random(5)
def build(name,rows,shown=None,ledger=None,extra=(),observed=None,ds=days):
    p=D+name; shutil.rmtree(p,ignore_errors=True); os.makedirs(p)
    c=duckdb.connect(p+'/snapshot.duckdb'); c.execute('create table orders(order_id varchar, day date, region varchar, amount double, load_id varchar)'); c.executemany('insert into orders values(?,?,?,?,?)',rows)
    c.execute('create table daily_report as select day, round(sum(amount),2) as total from orders group by day')
    tot={str(a):b for a,b in c.execute('select day,total from daily_report').fetchall()}
    if shown is not None: c.execute('update daily_report set total=? where day=?',[shown,T])
    n={str(a):b for a,b in c.execute('select day,count(*) from orders group by day').fetchall()}; c.close()
    J=lambda f,x: json.dump(x,open(f'{p}/{f}','w'))
    J('jobs.json',dict(load_orders=dict(inputs=[],outputs=['orders']),build_report=dict(inputs=['orders'],outputs=['daily_report']),finance_view=dict(inputs=['daily_report'],outputs=[])))
    J('sql.json',dict(build_report='SELECT day, ROUND(SUM(amount),2) AS total FROM orders GROUP BY day'))
    J('runs.json',[dict(job=j,day=d,status='SUCCESS',start=f'{d}T0{h}:00:00',end=f'{d}T0{h}:05:00') for d in ds for h,j in((1,'load_orders'),(2,'build_report'))]+list(extra))
    L={d:tot[d] for d in ds}; L[T]=ledger if ledger is not None else tot[T]; J('ledger.json',L)
    J('metrics.json',{t:{d:dict(rows=v[d],null_share=0.0,dup_share=0.0) for d in ds} for t,v in dict(orders=n,daily_report={d:1 for d in ds}).items()})
    J('changes.json',[]); J('alert.json',dict(id='A1',day=T,node='finance_view',kind='other',fired_at=f'{T}T06:00:00',summary='total looks unusual for the day',observed=observed if observed is not None else (shown if shown is not None else tot[T])))
    k=court.investigate(p); s=k if isinstance(k,dict) else k.summary
    print(f"{name:32s} {s.get('verdict'):22s} {s.get('band')} | {str(s.get('why') or s.get('root') or s.get('closure'))[:230]}")
base=lambda ds=days,n=100: [[f'{d}-{i}',d,'north' if i%2 else 'south',round(rnd.uniform(5,15),2),'L1'] for d in ds for i in range(n)]
b=base(); build('calm',b)
today=[r for r in b if r[1]==T]
build('R2_100_orders_replayed_new_ids',b+[[r[0]+'-b',*r[1:4],'L2'] for r in today])
build('R2_same_ids_new_load',b+[[*r[:4],'L2'] for r in today])
build('R2_double_real_orders',b+[[f'x{i}',T,'north' if i%2 else 'south',round(rnd.uniform(5,15),2),'L2'] for i in range(100)])
build('S1_alert_500_no_rerun',b,observed=500)
build('S1_alert_500_unrelated_job_ran',b,observed=500,extra=[dict(job='newsletter',day=T,status='SUCCESS',start=f'{T}T07:00:00',end=f'{T}T07:05:00')])
build('S1_failed_step_and_rerun',b,observed=500,extra=[dict(job='load_orders',day=T,status='FAILED',start=f'{T}T03:00:00',end=f'{T}T03:05:00',error='connection reset'),dict(job='newsletter',day=T,status='SUCCESS',start=f'{T}T07:00:00',end=f'{T}T07:05:00')])
k=lambda ds: [[f'{d}-{r}',d,r,(80. if r=='north' else 120.) if d==T else 100.,'L1'] for d in ds for r in('north','south')]
build('K1_killer_3_earlier_days',k(days[-4:]),ds=days[-4:]); build('K1_killer_9_earlier_days',k(days))
import secant_court.parts as P
print('--- sweep: replayed under new ids, several sizes and seeds')
for on in ((True,False) if hasattr(P,'VOLUME') else (None,)):
    if on is not None: P.VOLUME=on
    for share in (0.5,1,2):
        for how in ('new ids','same ids, new load'):
            from collections import Counter; C=Counter()
            for sd in range(6):
                rnd.seed(100+sd); b=base(n=60); today=[r for r in b if r[1]==T]; more=[]
                for q in range(int(share) or 1):
                    more+=[[r[0]+(f'-r{q}' if how=='new ids' else ''),*r[1:4],f'L{q+2}'] for r in (today if share>=1 else today[:30])]
                import io,contextlib; s=io.StringIO()
                with contextlib.redirect_stdout(s): build('sweep',b+more)
                C[' '.join(s.getvalue().split()[1:3])]+=1
            print('VOLUME',on,'extra',share,'x',how,dict(C))
