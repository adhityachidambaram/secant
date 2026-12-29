"""Native evidence folders for the core. One orders table, one SQL report, a ledger. Edits listed as (summary, removes-region or None)."""
import sys; sys.path.insert(0,'/root/work/aud'); from mk import *
def native(out,edits,innocent=0,n=14,seed=1,regions=20,rows=400,legit=0,value_first=None,extra=None,mult=()):
    out=fresh(out); r=random.Random(seed); ds=days(n); d=ds[-1]
    regs=[f'R{i:02d}' for i in range(regions)]
    data=[(x,i,regs[i%regions],round(r.uniform(10,90),2)) for x in ds for i in range(rows)]
    con=duckdb.connect(str(out/'snapshot.duckdb'))
    con.execute('create table orders(day date,order_no integer,region varchar,amount double)'); bulk(con,'orders',data)
    truth={x:sum(a for y,_,_,a in data if y==x) for x in ds}
    base=['SELECT day, SUM(amount) AS revenue','FROM orders','WHERE amount > 0']; lines=list(base); changes=[]; t=0
    seq=[('bad',e) for e in edits]+[('ok',i) for i in range(innocent)]; r.shuffle(seq)
    for kind,e in seq:
        before='\n'.join(lines+['GROUP BY 1'])
        if kind=='bad': lines.append(f"  AND region <> '{e}'"); s=f'Leave out the test shop {e}'
        else: lines.append(f'  AND order_no <> -{e+1}'); s=f'Skip placeholder order {e+1}'
        t+=1; changes.append(dict(id=f'chg-{"B" if kind=="bad" else "I"}{e}',at=f'{ds[-2]}T{8+t//60:02d}:{t%60:02d}:00',kind='sql',target='build_revenue',summary=s,before=before,after='\n'.join(lines+['GROUP BY 1'])))
    sql='\n'.join(lines+['GROUP BY 1'])
    con.execute('create table revenue(day date,revenue double)')
    for x in ds:
        v=truth[x] if x!=d else sum(a for y,_,g,a in data if y==d and g not in edits)
        con.execute('insert into revenue values (?,?)',[x,v])
    obs=con.execute('select revenue from revenue where day=?',[d]).fetchone()[0]
    m={}
    for tb,c in (('orders','amount'),('revenue','revenue')): m[tb]={str(a):dict(rows=b,mean=c2) for a,b,c2 in con.execute(f'select day,count(*),avg({c}) from {tb} group by 1').fetchall()}
    con.close()
    w=lambda f,v:(out/f).write_text(json.dumps(v))
    w('alert.json',dict(id='A',day=d,node='report',fired_at=f'{d}T06:00:00',kind='value_mismatch',observed=obs,expected=truth[d],metric='revenue'))
    w('jobs.json',{'load_orders':dict(inputs=[],outputs=['orders']),'build_revenue':dict(inputs=['orders'],outputs=['revenue']),'report':dict(inputs=['revenue'],outputs=[])})
    w('runs.json',[dict(job=j,day=x,status='SUCCESS',start=f'{x}T0{h}:00:00') for x in ds for j,h in (('load_orders',1),('build_revenue',2),('report',3))])
    w('changes.json',changes); w('sql.json',{'build_revenue':sql}); w('metrics.json',m); w('ledger.json',truth); (out/'logs.jsonl').write_text('')
    if extra: extra(out)
    return out
if __name__=='__main__':
    from secant_court import court
    import time,resource
    k,inn=int(sys.argv[1]),int(sys.argv[2]); p=native(f'/root/work/audout/b6/{k}_{inn}',[f'R{i:02d}' for i in range(k)],inn)
    t=time.time(); x=court.investigate(p); bad={c for c in x['suspects'] if c.startswith('change:chg-B')}; got={x['root'],*(x.get('causes') or []),*x['others_confirmed']}-{None}
    print(f'{k} real faults, {inn} harmless edits: {time.time()-t:.1f}s {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024}MB {x["verdict"]} {x["band"]} root={x["root"]} causes={x.get("causes")} right={len(got&bad)}/{k} wrong={sorted(got-bad)} cleared-but-guilty={sorted(s for s in bad if x["suspects"][s]["verdict"]=="CLEARED")} repair={x["repair"] and (x["repair"]["status"],x["repair"]["members"],x["repair"]["residual"])}')
