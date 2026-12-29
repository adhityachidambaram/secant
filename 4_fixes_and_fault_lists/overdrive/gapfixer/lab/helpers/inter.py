"""Faults that multiply each other, among honest edits that move the total and that the ledger already includes."""
import sys; sys.path.insert(0,'/root/work/aud'); from mk import *
from secant_court import court
import time
def case(out,factors,legit,seed):
    out=fresh(out); r=random.Random(seed); ds=days(10); d=ds[-1]; regs=[f'R{i:02d}' for i in range(20)]
    data=[(x,i,regs[i%20],round(r.uniform(10,90),2)) for x in ds for i in range(400)]
    con=duckdb.connect(str(out/'snapshot.duckdb')); con.execute('create table orders(day date,order_no integer,region varchar,amount double)'); bulk(con,'orders',data)
    sel=['SELECT day, SUM(amount','  ) AS revenue','FROM orders','WHERE amount > 0','GROUP BY 1']; ch=[]; seq=[('B',f) for f in factors]+[('L',g) for g in legit]; r.shuffle(seq)
    for t,(k,e) in enumerate(seq):
        b='\n'.join(sel); 
        if k=='B': sel.insert(1,f'  * {e}'); s=f'Apply the {e} factor'
        else: sel.insert(-1,f"  AND region <> '{e}'"); s=f'Leave closed region {e} out'
        ch.append(dict(id=f'{k}{t}',at=f'{ds[-2]}T10:{t:02d}:00',kind='sql',target='build_revenue',summary=s,before=b,after='\n'.join(sel)))
    sql='\n'.join(sel); q=lambda s,x: con.execute(f'select * from ({s}) where day=?',[x]).fetchone()[1]
    good='\n'.join(l for l in sel if not l.startswith('  *')); 
    con.execute('create table revenue(day date,revenue double)')
    for x in ds: con.execute('insert into revenue values (?,?)',[x,q(sql,d) if x==d else sum(a for y,_,_,a in data if y==x)])
    truth={x:sum(a for y,_,_,a in data if y==x) for x in ds}; truth[d]=q(good,d); obs=q(sql,d)
    m={t:{str(a):dict(rows=b,mean=c2) for a,b,c2 in con.execute(f'select day,count(*),avg({c}) from {t} group by 1').fetchall()} for t,c in (('orders','amount'),('revenue','revenue'))}; con.close()
    w=lambda f,v:(out/f).write_text(json.dumps(v))
    w('alert.json',dict(id='A',day=d,node='report',fired_at=f'{d}T06:00:00',kind='value_mismatch',observed=obs,expected=truth[d]))
    w('jobs.json',{'load_orders':dict(inputs=[],outputs=['orders']),'build_revenue':dict(inputs=['orders'],outputs=['revenue']),'report':dict(inputs=['revenue'],outputs=[])})
    w('runs.json',[dict(job=j,day=x,status='SUCCESS',start=f'{x}T0{h}:00:00') for x in ds for j,h in (('load_orders',1),('build_revenue',2),('report',3))])
    w('changes.json',ch); w('sql.json',{'build_revenue':sql}); w('metrics.json',m); w('ledger.json',truth); w('past_incidents.json',[]); (out/'logs.jsonl').write_text(json.dumps(dict(ts=f'{d}T02:00:00',node='build_revenue',level='INFO',msg='run finished')))
    return out
if __name__=='__main__':
    F,L,S=eval(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]); full=n=wrong=0; note=[]
    for s in range(S):
        x=court.investigate(case(f'/root/work/audout/b7/{abs(hash((sys.argv[1],L)))}_{s}',F,[f'R{i:02d}' for i in range(L)],s))
        got={c.split(':')[1] for c in {x['root'],*(x.get('causes') or [])}-{None}}; bad={c[7:] for c in x['suspects'] if c.startswith('change:B') and '1.0 factor' not in x['suspects'][c]['summary']}
        full+=got==bad; wrong+=bool(got-bad); note.append((x['verdict'][:6],x['band'],len(got&bad),len(got-bad)))
    print(f'factors {F}, {L} honest edits that move the total: all and only the guilty {full}/{S}, something not guilty named {wrong}/{S}; (verdict, band, guilty named, honest named) {sorted(set(note))}')
