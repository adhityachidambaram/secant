"""Desk's checks of the reviewers' points on round 10. python r10.py REPO"""
import sys,os,csv,json,shutil,subprocess
R=sys.argv[1]; D='/root/w/t10/'
days=[f'2026-12-{d:02d}' for d in range(12,22)]; T=days[-1]
def write(name,orders,report,ledger,runs,alert,sql="SELECT day, SUM(amount) AS total FROM orders GROUP BY day"):
    p=D+name; shutil.rmtree(p,ignore_errors=True); os.makedirs(p)
    def w(f,h,rows):
        with open(f'{p}/{f}','w',newline='') as x: c=csv.writer(x); c.writerow(h); c.writerows(rows)
    w('orders.csv',['order_id','day','region','amount','load_id'],orders)
    w('report.csv',['day','total'],report); w('ledger.csv',ledger[0],ledger[1]); w('runs.csv',['job','day','status','start','end'],runs)
    open(f'{p}/daily_report.sql','w').write(sql+'\n'); json.dump(alert,open(f'{p}/incident.json','w'))
def orders(n=lambda d:100,am=lambda d,i:10.0,load=lambda d,i:'L1'):
    out=[]
    for d in days:
        for i in range(n(d)): out.append([f'{d}-{i}',d,'north' if i%2 else 'south',am(d,i),load(d,i)])
    return out
def runs(extra=()): return [r for d in days for r in (['load_orders',d,'SUCCESS',f'{d}T01:00:00Z',f'{d}T01:05:00Z'],['daily_report',d,'SUCCESS',f'{d}T02:00:00Z',f'{d}T02:05:00Z'])]+list(extra)
al=lambda obs,s='daily_report total looks unusual': dict(kind='other',id='A1',day=T,node='daily_report',job='daily_report',fired_at=f'{T}T06:00:00Z',summary=s,observed=obs)
rep=lambda t:[[d,1000] for d in days[:-1]]+[[T,t]]
led=lambda t:(['day','total'],[[d,1000] for d in days[:-1]]+[[T,t]])
write('calm',orders(),rep(1000),led(1000),runs(),al(1000))
# R1: two ledger rows for the day, nothing tells them apart. Report doubled (2000) by a double load; ledger says 1000 and 2000
dbl=orders(n=lambda d:200 if d==T else 100,load=lambda d,i:'L2' if i>=100 else 'L1')
write('R1_two_rows_last_agrees',dbl,rep(2000),(['day','total'],led(1000)[1]+[[T,2000]]),runs(),al(2000))
write('R1_two_rows_last_right',dbl,rep(2000),(['day','total'],[[d,1000] for d in days[:-1]]+[[T,2000],[T,1000]]),runs(),al(2000))
write('R1_one_row',dbl,rep(2000),led(1000),runs(),al(2000))
# R2: 100 orders replayed under new ids, report and ledger (fed by the same rows) both doubled
write('R2_replayed_new_ids',dbl,rep(2000),led(2000),runs(),al(2000))
same=[r if i<100*len(days) else r for i,r in enumerate(dbl)]
re=[[r[0]+('b' if r[4]=='L2' else ''),*r[1:]] for r in dbl]
import random
rnd=random.Random(3); amt={}
def am(d,i): return amt.setdefault((d,i%100),round(rnd.uniform(5,15),2))
o=orders(n=lambda d:200 if d==T else 100,am=am,load=lambda d,i:'L2' if i>=100 else 'L1')
tot={d:round(sum(r[3] for r in o if r[1]==d),2) for d in days}
write('R2_replayed_same_amounts',o,[[d,tot[d]] for d in days],(['day','total'],[[d,tot[d]] for d in days]),runs(),al(tot[T]))
# S1: the alert saw 500, the table now holds 1000 = ledger, and only an unrelated job ran after the alert
write('S1_no_rerun',orders(),rep(1000),led(1000),runs(),al(500,'daily_report total 500 is far below normal'))
write('S1_unrelated_ran',orders(),rep(1000),led(1000),runs([['newsletter',T,'SUCCESS',f'{T}T07:00:00Z',f'{T}T07:05:00Z']]),al(500,'daily_report total 500 is far below normal'))
# K1: ChatGPT's killer case: north 80, south 120 against 100/100, 3 earlier days, and the same with 9 days
for k,ds in (('K1_3days',days[-4:]),('K1_9days',days)):
    o=[[f'{d}-{r}',d,r,(80 if r=='north' else 120) if d==T else 100,'L1'] for d in ds for r in('north','south')]
    write(k,o,[[d,200] for d in ds],(['day','total'],[[d,200] for d in ds]),[r for r in runs() if r[1] in ds],al(200))
for n in sorted(os.listdir(D)):
    x=subprocess.run(['/root/w/venv/bin/python','/root/w/enemy/one.py',R,D+n],capture_output=True,text=True,cwd=R)
    j=next((json.loads(l[2:]) for l in x.stdout.split('\n') if l.startswith('@@')),None)
    print(n,'|',{k:j.get(k) for k in('status','verdict','root','causes','band','falsealarm','err')} if j else x.stderr[-300:]); 
    if j: print('    ',(j.get('summary') or '')[:260],(j.get('src') or {}).get('assumed'))
