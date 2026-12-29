"""The outside reviewers' claims on a7b515a, each tried on its own code. Usage: python w_claims.py <repo> <warehouse incidents>"""
import sys; sys.path.insert(0,sys.argv[1])
from pathlib import Path
from datetime import datetime, timezone
from secant_court import where, parts
from secant_court.bundle import Bundle
from secant_court.replay import rebuild
iso=lambda s: datetime.fromtimestamp(s,timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
T0=1767225600
# R1: a change made after the estimated start, its value repeated by the errors that follow, one unrelated warning before it
ch=dict(id='c1',target='pay',at=iso(T0+120),summary='Move payments to the new database host',before='db_host: db-old.shop.net',after='db_host: db-primary.shop.net',kind='deploy')
err=['connection refused by db-primary.shop.net:5432 (OperationalError)']
for name,early in (('no line before the change',lambda u:[]),('unrelated warning before it',lambda u:['cache warmup took 900 ms']),('same trouble before it',lambda u:['connection refused by db-old.shop.net:5432'])):
    f,how=where._the_change([ch],err,T0,early); print('R1',name,'->',f and f['id'],'|',how[:90])
# COR-01: a view that can't run
folder=next(p for p in sorted(Path(sys.argv[2]).iterdir()) if p.is_dir())
import json
day=json.loads((folder/'alert.json').read_text())['day']
with Bundle(folder) as b:
    t=[x for x in b.tables()]
    for x in t[:6]:
        try: print('COR-01',x,rebuild(b,day,{},{x:'SELECT nonsense( FROM nowhere'}))
        except Exception as e: print('COR-01 RAISED',x,type(e).__name__,e)
    r=b.redactor; shown=[r.redact_text(v) for v in ('ana@shop.com','raj@shop.com','ana@shop.com')]
    print('ARC-01 two addresses keep two names:',len(set(shown))==2)
# SEC-01: a part's name made to break out of the quotes
import duckdb
bad="x'); DROP TABLE t; --"
c=duckdb.connect(); c.execute('create table t(p varchar)'); c.execute('insert into t values (?),(?)',[bad,'ok'])
lst="'"+bad.replace("'","''")+"'"; print('SEC-01',c.execute(f"select p from t where p not in ({lst})").fetchall(),c.execute('show tables').fetchall())
# GEN-01
class B:
    def __init__(s,vals): s.c=duckdb.connect(); s.c.execute('create table r(day varchar,k varchar,v double)'); [s.c.execute('insert into r values (?,?,?)',[f'2026-01-{i+1:02d}','eu',v]) for i,v in enumerate(vals)]
    def con(s): return s.c.cursor()
class C: pass
for name,v in (('swings round zero, today inside',[-50,40,-45,50,-40,48,20]),('swings, a little outside',[-50,40,-45,50,-40,48,70]),('always 0, today 0.02',[0,0,0,0,0,0,.02])):
    k=C(); k.b=B(v); k.day='2026-01-07'; print('GEN-01',name,'-> moved:',parts._moved(k,'r','k','day',['v']))
