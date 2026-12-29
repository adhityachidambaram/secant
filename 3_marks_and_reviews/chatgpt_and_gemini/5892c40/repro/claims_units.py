import sys,time,tempfile,json; sys.path.insert(0,'/root/w/repo6')
from pathlib import Path
from secant_court.mechanism import acts,echoed,_TOKEN,failures,fit
from secant_court.words import norm_ts
import re
print('G1 C-03 newline:',acts(dict(summary='Update config.\nAnd bump dependency')))
print('G1 G-01 version tag:',_TOKEN.findall('image: shop:v1.2.3-alpha.1+git_abcdef'), echoed(dict(before='image: shop:v1.2.2',after='image: shop:v1.2.3-alpha.1+git_abcdef'),['crash in v1.2.3-alpha.1+git_abcdef']))
for t in ('2026/12/28 11:30:34','28/12/2026 11:30:34','2026-12-28T11:30:34Z'):
    try: print('G1 N2',t,'->',norm_ts(t))
    except Exception as e: print('G1 N2',t,type(e).__name__)
print('G1 N1 pay in payment:',bool(re.search(r'\bpay\b','payment-gateway-v2 denied')),'| order in order-history:',bool(re.search(r'\border\b','order-history denied: permission denied')))
print('GPT N4 stated line matches _WORK_LEFT:',end=' ')
from secant_court import observe; print(observe._WORK_LEFT.search('ledger is still closing; report rows are missing'))
print('quoted name:',__import__('secant_court.bundle',fromlist=['quoted']).quoted('a" ; DROP TABLE x; --'))
import duckdb; c=duckdb.connect(); from secant_court.bundle import quoted
bad='c") , 1); DROP TABLE t; --'; c.execute(f'create table t ({quoted(bad)} varchar)'); print('injection try',c.execute(f'select {quoted(bad)} from t').fetchall(),c.execute('show tables').fetchall())
# yaml bomb
from ingest.anything.assemble import read_any
from ingest.anything.sources import _answers
b='a: &a ["x","x","x","x","x","x","x","x","x"]\n'
for i in range(1,9): p='abcdefghij'[i-1]; q='abcdefghij'[i]; b+=f'{q}: &{q} ['+','.join([f'*{p}']*9)+']\n'
t=time.time(); print('yaml bomb _answers',_answers(b.encode()),round(time.time()-t,2),'s')
import signal
def stop(*a): raise TimeoutError
signal.signal(signal.SIGALRM,stop)
for name in ('expected.yaml','settings.yaml'):
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'in'; f.mkdir(); (f/name).write_text(b); (f/'alert.json').write_text(json.dumps(dict(alerts=[dict(labels=dict(alertname='x',service='a'),startsAt='2026-12-28T01:00:00Z')])))
        signal.alarm(20); t=time.time()
        try: read_any(f,Path(d)/'out'); r='read'
        except BaseException as e: r=type(e).__name__
        signal.alarm(0); print('yaml bomb read_any',name,r,round(time.time()-t,1),'s')
lines=['order answered 200 in 12 ms for cart 1234']*500000
t=time.time(); n=sum(bool(re.search(rf"\b{re.escape('server')}\b",m) and 'access' in failures([m])) for m in lines); print('500,000 lines',round(time.time()-t,2),'s')
