"""Design exam, part B: telemetry.py and sqlguard.py, each claim tried. Usage: x_part_b.py <repo>"""
import sys,random,time,math; sys.path.insert(0,sys.argv[1])
from secant_court import telemetry as T, sqlguard as S
R=random.Random(1); N=60; CUT=40
def tele(**cols):
    t=[i*60. for i in range(N)]; return T.Telemetry(t,{k:[v(i) for i in range(N)] for k,v in cols.items()})
j=lambda level,after,w=.03:(lambda i:(level if i<CUT else after)*(1+R.uniform(-w,w)))
def who(tag,t):
    r=T.rank(t,CUT*60.); print(f"{tag:66s} first: {[(x.node,x.move.text) for x in r[:2]]}",flush=True)
print('--- A1/A3')
who('A1 idle job cpu 10->50, faulty service latency 100->300',tele(job_cpu=j(10,50),web_latency=j(100,300),web_cpu=j(30,31),db_latency=j(20,20),db_cpu=j(20,20)))
who('A3 pay latency x4 (fault, no own rise); web retries, cpu x2',tele(pay_latency=j(50,200),pay_cpu=j(20,20),web_latency=j(120,270),web_cpu=j(15,31)))
who('A3 the same, web cpu x1.9',tele(pay_latency=j(50,200),pay_cpu=j(20,20),web_latency=j(120,270),web_cpu=j(15,28)))
print('--- MA-1')
who('MA-1 db slow x5; cache cut off early, short waits up x1.6',tele(db_latency=j(100,500),db_cpu=j(20,20),cache_latency=j(5,8),cache_cpu=j(10,10)))
print('--- MA-2, a measure that was always zero')
who('idle_disk 0 -> 0.000001 beside web latency x6',tele(idle_disk=lambda i:0. if i<CUT else 1e-6,web_latency=j(100,600),web_cpu=j(20,21)))
who('batch_mem 0 -> 0.3 beside db cpu x4 and latency x6',tele(batch_mem=lambda i:0. if i<CUT else .3,db_latency=j(100,600),db_cpu=j(20,80)))
who('the same, web also has mem that grew by 40',tele(batch_mem=lambda i:0. if i<CUT else .3,web_mem=j(100,160),db_latency=j(100,600),db_cpu=j(20,80)))
who('worker_errors 0 -> 0.001 beside db latency x6',tele(worker_errors=lambda i:0. if i<CUT else .001,db_latency=j(100,600),db_cpu=j(20,80)))
print('--- A2 everything silent')
gone=lambda level:(lambda i:level*(1+R.uniform(-.03,.03)) if i<CUT else None)
who('all three services stop reporting',tele(a_latency=gone(10),b_latency=gone(20),c_cpu=gone(5)))
who('one of three stops reporting',tele(a_latency=gone(10),b_latency=j(20,20),c_cpu=j(5,5)))
print('--- A6, ME-1, FM-1, AW-1 the SQL guard')
for q in ("SELECT current_user","SELECT * FROM t USING SAMPLE 10 PERCENT","SELECT * FROM t TABLESAMPLE reservoir(5)","SELECT SUM(x) FROM (SELECT x FROM t LIMIT 100)","SELECT any_value(x), first(x), arg_max(x,y) FROM t","SELECT row_number() OVER () FROM t","SELECT list(x)[1] FROM t",
          "SELECT getenv('HOME')","SELECT current_database(), current_schema()","SELECT version()","SELECT repeat('x',1000000000)","SELECT * FROM read_csv('/etc/hosts')","SELECT * FROM '/etc/hosts'","SELECT content FROM read_text('/etc/hosts')","SELECT * FROM query('SELECT random()')","SELECT * FROM query_table('t')",
          "SELECT * FROM glob('/*')","SELECT * FROM duckdb_settings()","SELECT * FROM information_schema.tables","SELECT * FROM pragma_database_list","SELECT count(*) FROM range(1000000000000)","SELECT random()","SELECT hash(random())","COPY t TO 'x.csv'","SELECT 1; DROP TABLE t","ATTACH 'x.db'","SELECT now","SELECT t.today FROM t","SELECT current_user_id FROM t",'SELECT "session_user" FROM t',"SELECT getvariable('x')","SELECT epoch_ms(current_localtimestamp())","SELECT age(TIMESTAMP '2020-01-01')","SELECT write_log('x')","SELECT * FROM t AS OF (VERSION => 1)"):
    e=S.inspect(q); print(f"  {q[:62]:62s} {e.verdict:13s} {e.reason[:60]}")
for n in (1000,100000,1000000):
    q='SELECT '+'('*n+'1'+')'*n; t=time.time()
    try: v=S.inspect(q).verdict
    except BaseException as ex: v=type(ex).__name__
    print(f'  {n} brackets: {v} {time.time()-t:.2f}s',flush=True)
q='SELECT '+'+'.join(['1']*200000); t=time.time()
try: v=S.inspect(q).verdict
except BaseException as ex: v=type(ex).__name__
print('  200,000 additions:',v,f'{time.time()-t:.2f}s',flush=True)
from secant_court.mechanism import acts,failures,fit
for ch in (dict(summary='Increase warehouse memory',before='memory: 8GB',after='memory: 16GB'),dict(summary='Reduce warehouse memory',before='memory: 16GB',after='memory: 8GB'),dict(summary='Increase warehouse memory')):
    e=['memory limit exceeded while running query']; print('A5',ch['summary'],ch.get('after'),'acts',acts(ch),'failures',failures(e),'fit',fit(ch,failures(e)))
import csv,io,tracemalloc
b=io.StringIO(); w=csv.writer(b); w.writerow(['time']+[f's{i}_cpu' for i in range(20)]); [w.writerow([i]+[1.5]*20) for i in range(200000)]
b.seek(0); t=time.time(); tracemalloc.start(); T.parse(b); print(f'AW-2 200,000 rows x 20: {time.time()-t:.1f}s (tracing on), {tracemalloc.get_traced_memory()[1]/1e6:.0f} MB')
