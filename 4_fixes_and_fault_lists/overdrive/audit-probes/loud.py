"""How the search grows with the number of edits that each move the total (one is the fault)."""
import sys; sys.path.insert(0,'/root/w/scripts'); import inter; from inter import *
import resource
n=int(sys.argv[1]); 
import mk
def many(out,n):
    out=fresh(out); r=random.Random(1); ds=days(8); d=ds[-1]; data=[(x,i,f'R{i%400:03d}',round(r.uniform(10,90),2)) for x in ds for i in range(800)]
    con=duckdb.connect(str(out/'snapshot.duckdb')); con.execute('create table orders(day date,order_no integer,region varchar,amount double)'); bulk(con,'orders',data)
    sel=['SELECT day, SUM(amount) AS revenue','FROM orders','WHERE amount > 0','GROUP BY 1']; ch=[]; cut=[f'R{i:03d}' for i in range(n)]
    for t,e in enumerate(cut):
        b='\n'.join(sel); sel.insert(-1,f"  AND region <> '{e}'"); ch.append(dict(id=f'c{t}',at=f'{ds[-2]}T10:{t//60:02d}:{t%60:02d}',kind='sql',target='build_revenue',summary=f'Leave shop {e} out',before=b,after='\n'.join(sel)))
    con.execute('create table revenue(day date,revenue double)'); truth={x:sum(a for y,_,_,a in data if y==x) for x in ds}
    obs=sum(a for y,_,g,a in data if y==d and g not in cut); 
    for x in ds: con.execute('insert into revenue values (?,?)',[x,obs if x==d else truth[x]])
    truth[d]=sum(a for y,_,g,a in data if y==d and g not in cut[1:])
    m={t:{str(a):dict(rows=b,mean=c2) for a,b,c2 in con.execute(f'select day,count(*),avg({c}) from {t} group by 1').fetchall()} for t,c in (('orders','amount'),('revenue','revenue'))}; con.close()
    w=lambda f,v:(out/f).write_text(json.dumps(v))
    w('alert.json',dict(id='A',day=d,node='report',fired_at=f'{d}T06:00:00',kind='value_mismatch',observed=obs,expected=truth[d]))
    w('jobs.json',{'load_orders':dict(inputs=[],outputs=['orders']),'build_revenue':dict(inputs=['orders'],outputs=['revenue']),'report':dict(inputs=['revenue'],outputs=[])})
    w('runs.json',[dict(job=j,day=x,status='SUCCESS',start=f'{x}T0{h}:00:00') for x in ds for j,h in (('load_orders',1),('build_revenue',2),('report',3))])
    w('changes.json',ch); w('sql.json',{'build_revenue':'\n'.join(sel)}); w('metrics.json',m); w('ledger.json',truth); (out/'logs.jsonl').write_text(json.dumps(dict(ts=f'{d}T02:00:00',node='build_revenue',level='INFO',msg='run finished')))
    return out
p=many(f'/root/w/b11/{n}',n); t=time.time(); x=court.investigate(p)
print(f'{n} edits that move the total: {time.time()-t:.1f}s, {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024} MB, {x["verdict"]} {x["band"]} root={x["root"]} causes={x.get("causes")} worlds={x["repair"] and x["repair"]["worlds_compared"]}, replays {x["usage"]["replays"]}, within_budget={x["within_budget"]}',flush=True)
