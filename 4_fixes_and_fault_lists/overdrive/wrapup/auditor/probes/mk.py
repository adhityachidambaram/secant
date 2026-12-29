"""Makers for the audit's probes. Everything here is made up; seeds are fixed."""
import json, random, pathlib, shutil, datetime as dt, sys
sys.path.insert(0,'/root/w/repo')
import duckdb
D0=dt.date(2026,12,21)
def days(n): return [str(D0-dt.timedelta(days=i)) for i in range(n,-1,-1)]
def fresh(p):
    p=pathlib.Path(p); shutil.rmtree(p,ignore_errors=True); p.mkdir(parents=True); return p
def raw_orders(out,seed=1,n=14,ledger_rows=None,datefmt=None,extra=None,report_factor=1.0,noise=0.0):
    """A warehouse export nobody agreed on: orders.csv, daily_revenue.csv, ledger.csv, runs.csv, changes.json, alert.json, query."""
    out=fresh(out); r=random.Random(seed); f=datefmt or (lambda s:s)
    ds=days(n); tot={}
    regs=['EU','US','APAC']; rows=[]; byreg={}
    for d in ds:
        for i in range(120):
            g=r.choice(regs); a=round(r.uniform(10,90),2); rows.append((f(d),f'{d}-{i}',g,a)); byreg[d,g]=byreg.get((d,g),0)+a
        tot[d]=round(sum(byreg.get((d,g),0) for g in regs),2)
    (out/'orders.csv').write_text('order_date,order_id,region,amount\n'+'\n'.join(','.join(map(str,x)) for x in rows))
    rep={d:round(tot[d]*(report_factor if d==ds[-1] else 1),2) for d in ds}
    (out/'daily_revenue.csv').write_text('day,revenue\n'+'\n'.join(f'{f(d)},{rep[d]}' for d in ds))
    if ledger_rows=='region': (out/'ledger.csv').write_text('day,region,amount\n'+'\n'.join(f'{f(d)},{g},{round(byreg[d,g],2)}' for d in ds for g in regs))
    else: (out/'ledger.csv').write_text('day,amount\n'+'\n'.join(f'{f(d)},{tot[d]}' for d in ds))
    (out/'queries').mkdir(); (out/'queries/daily_revenue.sql').write_text('SELECT order_date AS day, ROUND(SUM(amount),2) AS revenue FROM orders GROUP BY 1')
    (out/'runs.csv').write_text('job,day,status,start\n'+'\n'.join(f'{j},{d},success,{d}T0{h}:00:00' for d in ds for j,h in (('orders',1),('daily_revenue',3))))
    d=ds[-1]
    (out/'alert.json').write_text(json.dumps(dict(id='A1',day=d,table='daily_revenue',fired_at=f'{d}T06:00:00',title=f'daily_revenue looks unusual',observed=rep[d],severity='high')))
    if extra: extra(out)
    return out
T0=1797843600.0 # 2026-12-21T05:00:00Z-ish
def iso(t): return dt.datetime.fromtimestamp(t,dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
def services(out,culprit='payments',seed=1,log_scale=0,traces=True,fault_at=None):
    """web -> cart -> payments -> bank ; web -> search. culprit starts to fail with its own error lines."""
    out=fresh(out); r=random.Random(seed); start=T0; fault=start+3600; end=start+5400
    calls={'web':['cart','search'],'cart':['payments'],'payments':['bank'],'bank':[],'search':[]}
    spans=[];n=0
    def go(s,t,tr,parent,bad):
        nonlocal n; n+=1; sid=f's{n}'; base=t; t+=0.005+r.random()*0.003; st=200
        for c in calls[s]:
            t,cs=go(c,t,tr,sid,bad); 
            if cs>=500: st=500
        if s==culprit and bad and r.random()<.6: st=500; t+=0.2
        spans.append(dict(trace=tr,service=s,start=base,duration_ms=round((t-base)*1000,3),status_code=st,span_id=sid,parent_id=parent)); return t+0.001,st
    for k in range(900):
        t=start+k*6; go('web',t,f't{k}','',t>=fault)
    if traces: (out/'traces.jsonl').write_text('\n'.join(json.dumps(x) for x in spans))
    lines=[]
    for k in range(180):
        t=start+k*30
        for s in calls: lines.append((t,s,'INFO',f'handled {r.randrange(100)} requests'))
        if t>=fault:
            for _ in range(3): lines.append((t+r.random()*29,culprit,'ERROR','pool exhausted: could not get a worker from its own pool'))
    for k in range(log_scale):
        t=start+ (end-start)*k/log_scale; lines.append((t,'web','WARN',f'slow render of page {r.randrange(1000)}'))
    lines.sort()
    (out/'app.log').write_text('\n'.join(f'{iso(t)}Z {l} {s}: {m}' for t,s,l,m in lines))
    (out/'alert.json').write_text(json.dumps(dict(id='A1',service='web',title='High error rate on web',fired_at=iso(fault+300),started_at=iso(fault),severity='critical')))
    return out
def bulk(con,table,rows):
    import tempfile,csv as c,os
    f=tempfile.NamedTemporaryFile('w',suffix='.csv',delete=False,newline=''); c.writer(f).writerows(rows); f.close(); con.execute(f"insert into {table} select * from read_csv('{f.name}',header=false)"); os.unlink(f.name)
