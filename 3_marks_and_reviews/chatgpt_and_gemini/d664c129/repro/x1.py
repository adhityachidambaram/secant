"""X1 on fresh shapes: days with repeated rows whose ledger is fed from the same rows (must never be called fine), and honest odd days (should be). python x1.py REPO [seeds]"""
import sys,os,json,shutil,random,datetime
from collections import Counter,defaultdict
R=sys.argv[1]; S=int(sys.argv[2]) if len(sys.argv)>2 else 4; sys.path.insert(0,R)
import duckdb
from secant_court import court
days=[f'2026-11-{d:02d}' for d in range(9,21)]; T=days[-1]
P='/tmp/x1_'+os.path.basename(R)
def run(rows,cols):
    shutil.rmtree(P,ignore_errors=True); os.makedirs(P); c=duckdb.connect(P+'/snapshot.duckdb')
    ty=dict(day='date',amount='double',loaded_at='timestamp'); c.execute('create table sales('+','.join(f"{x} {ty.get(x,'varchar')}" for x in cols)+')')
    c.executemany(f"insert into sales values({','.join('?'*len(cols))})",[[r[x] for x in cols] for r in rows])
    c.execute('create table revenue as select day, round(sum(amount),2) as total from sales group by day')
    tot={str(a):b for a,b in c.execute('select day,total from revenue').fetchall()}; n={str(a):b for a,b in c.execute('select day,count(*) from sales group by day').fetchall()}; c.close()
    J=lambda f,x: json.dump(x,open(f'{P}/{f}','w'))
    J('jobs.json',dict(load_sales=dict(inputs=[],outputs=['sales']),build_revenue=dict(inputs=['sales'],outputs=['revenue']),board=dict(inputs=['revenue'],outputs=[])))
    J('sql.json',dict(build_revenue='SELECT day, ROUND(SUM(amount),2) AS total FROM sales GROUP BY day'))
    J('runs.json',[dict(job=j,day=d,status='SUCCESS',start=f'{d}T0{h}:00:00',end=f'{d}T0{h}:05:00') for d in days for h,j in((1,'load_sales'),(2,'build_revenue'))])
    J('ledger.json',tot); J('metrics.json',dict(sales={d:dict(rows=n[d]) for d in days},revenue={d:dict(rows=1) for d in days})); J('changes.json',[])
    J('alert.json',dict(id='R7',day=T,node='board',kind='other',fired_at=f'{T}T06:00:00',summary='total looks unusual for the day',observed=tot[T]))
    k=court.investigate(P); k=k if isinstance(k,dict) else k.summary; return k['verdict'],k.get('band')
def world(rnd,prices,n=70):
    pl=[round(rnd.uniform(4,60),2) for _ in range(15)]; am=lambda: rnd.choice(pl) if prices else round(rnd.uniform(5,40),2); k=[0]
    def row(d,region=None):
        k[0]+=1; return dict(sale_id=f's{k[0]:06d}',day=d,region=region or rnd.choice(['north','south','west']),customer=f'c{rnd.randrange(900)}',amount=am(),load_no=f'L-{d}',loaded_at=f'{d} 01:0{rnd.randrange(6)}:{rnd.randrange(60):02d}')
    return row,[row(d) for d in days for _ in range(rnd.randint(int(n*.9),int(n*1.1)))]
def copy(rnd,r,how):
    r=dict(r)
    if 'id' in how: r['sale_id']='r'+r['sale_id']
    if 'load' in how: r['load_no']+='-2'; r['loaded_at']=f'{T} 03:1{rnd.randrange(9)}:00'
    if 'cent' in how: r['amount']=round(r['amount']+rnd.choice([-.01,.01]),2)
    if 'pct' in how: r['amount']=round(r['amount']*1.02,2)
    return r
BAD={}
for keys in(('load',),('id',),('id','load'),('id','load','cent'),('load','cent'),('id','load','pct')):
    for part,times in((1,1),(1,2),(.5,1),(.3,1),('north',1),('north',3)):
        BAD[f"{'+'.join(keys):13s} {'all' if part==1 else part if isinstance(part,str) else format(part,'.0%'):>5s} x{times}"]=(keys,part,times)
GOOD={'busy day x2':2,'busy day x3':3,'busy x1.5':1.5,'holiday x0.35':.35,'sale in north x3':'north'}
res=defaultdict(Counter)
SCH={'ids':['sale_id','day','region','customer','amount','load_no','loaded_at'],'no ids':['day','region','amount','load_no']}
for sd in range(S):
  for prices in(0,1):
    for sn,cols in SCH.items():
      for name,(keys,part,times) in BAD.items():
        if sn=='no ids' and keys[0]=='id': continue
        rnd=random.Random(70000+sd*97+prices); row,b=world(rnd,prices); today=[r for r in b if r['day']==T]
        some=today if part==1 else [r for r in today if r['region']=='north'] if part=='north' else rnd.sample(today,int(len(today)*part))
        res['BAD '+name][run(b+[copy(rnd,r,keys) for _ in range(times) for r in some],cols)]+=1
      for name,x in GOOD.items():
        rnd=random.Random(80000+sd*97+prices); row,b=world(rnd,prices); today=[r for r in b if r['day']==T]
        if x=='north': b+=[row(T,'north') for _ in range(2*sum(r['region']=='north' for r in today))]
        elif x>1: b+=[row(T) for _ in range(int(len(today)*(x-1)))]
        else: b=[r for r in b if r['day']!=T]+rnd.sample(today,int(len(today)*x))
        res['GOOD '+name+(' price list' if prices else '')][run(b,cols)]+=1
tb=[0,0]; tg=[0,0]
for k,c in res.items():
    f=c[('FALSE_ALARM','HIGH')]+sum(v for (a,b),v in c.items() if a=='FALSE_ALARM' and b!='HIGH'); n=sum(c.values()); t=tb if k[:3]=='BAD' else tg; t[0]+=f; t[1]+=n
    print(f"{k:44s} called fine {f} of {n}   {({' '.join(map(str,a)):v for a,v in c.items()})}")
print(f"BAD called fine {tb[0]} of {tb[1]}; GOOD called fine {tg[0]} of {tg[1]}")
