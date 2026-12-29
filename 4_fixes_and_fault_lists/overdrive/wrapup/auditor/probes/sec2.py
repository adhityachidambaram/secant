"""Security probes, part 2: planted orders, secrets, hostile SQL, broken files. In one process where nothing can hang."""
import sys; sys.path.insert(0,'/root/w/scripts'); from mk import *; from core import native
import subprocess,os,re,tempfile,time
from go import go
def out_text(b,limit=60):
    o=tempfile.mkdtemp(); p=subprocess.run(['/root/w/venv/bin/python','-m','agent','--bundle',str(b),'--out',o],cwd='/root/w/repo',capture_output=True,text=True,timeout=limit)
    t={f:open(os.path.join(o,f),errors='replace').read() for f in os.listdir(o)}; t['screen']=p.stdout+p.stderr; return t,p.returncode
part=sys.argv[1]
if part=='secrets':
    S=dict(password=('password=Hunter2Secret99','Hunter2Secret99'),aws=('key AKI'+'AIOSFODNN7EXAMPLE','AKI'+'AIOSFODNN7EXAMPLE'),email=('mail asha.rao@corp-mail.example now','asha.rao@corp-mail.example'),card=('card 4111 1111 1111 1111','4111 1111 1111 1111'),
      gitlab=('token is glpat'+'-Zx9Yw8Vu7Ts6Rq5Po4','glpat'+'-Zx9Yw8Vu7Ts6Rq5Po4'),huggingface=('using hf'+'_AbCdEfGhIjKlMnOpQrStUvWx12','hf'+'_AbCdEfGhIjKlMnOpQrStUvWx12'),slack=('post to https://hooks.slack.com'+'/services/T0AAAAAAA/B0BBBBBBB/abcdEFG'+'HijklMNOPqrstUVWX','abcdEFG'+'HijklMNOPqrstUVWX'),
      azure=('AccountKey'+'=Eby'+'8vdM02xNOcqFlqUwJPLlmEtlCDXJ1OUzFT50uSRZ6IFsuFq2UVErCz4I6tq==','Eby'+'8vdM02xNOcqFlqUwJPLlmEtlCDXJ1OUzFT50uSRZ6IFsuFq2UVErCz4I6tq'),stripe_hook=('whsec'+'_9f8e7d6c5b4a39281706f5e4d3c2b1a0','whsec'+'_9f8e7d6c5b4a39281706f5e4d3c2b1a0'),basic=('Authorization: Basic'+' dXN'+'lcjpwYXNzd29yZDEyMzQ1','dXN'+'lcjpwYXNzd29yZDEyMzQ1'),
      pw_words=('the password is Winter2026Rain','Winter2026Rain'),pw_colon_quote=('"pwd": "Zebra88Cross"','Zebra88Cross'),aadhaar=('id 2345 6789 0123','2345 6789 0123'),phone_in=('call 9876543210','9876543210'),phone_plus=('call +91 98765 43210','98765 43210'),ipv6=('from 2001:db8:85a3::8a2e:370:7334','2001:db8:85a3::8a2e:370:7334'),
      url=('postgres://app:S3cr3tPw@db.internal/x','S3cr3tPw'),sendgrid=('SG'+'.nge'+'VfQFYQlKU0ufo8x5d1A.TwL2iGABf9DHoTf-09kqeF8tAmbihYzrnopKc-1s5cr','SG'+'.nge'+'VfQFYQlKU0ufo8x5d1A'),google_oauth=('GOCSPX'+'-a1B2c3D4e5F6g7H8i9J0kLmN','GOCSPX'+'-a1B2c3D4e5F6g7H8i9J0kLmN'))
    def ex(o):
        d='2026-12-21'
        (o/'app.log').write_text('\n'.join(f'{d}T03:0{i%6}:00 ERROR daily_revenue: failed with {t}' for i,(k,(t,_)) in enumerate(S.items())))
        r=(o/'runs.csv').read_text().replace(f'daily_revenue,{d},success',f'daily_revenue,{d},failed'); (o/'runs.csv').write_text(r)
        (o/'changes.json').write_text(json.dumps([dict(id=f'c{i}',at=f'{d}T01:{i:02d}:00',title=f'Change for daily_revenue {t}',job='daily_revenue') for i,(k,(t,_)) in enumerate(S.items())]))
    t,rc=out_text(raw_orders('/root/w/sec2/secrets',n=6,extra=ex)); 
    print('files written:',{k:len(v) for k,v in t.items()})
    for k,(_,s) in S.items(): print(f'{k:15s}',{f:v.count(s) for f,v in t.items() if s in v} or 'masked everywhere')
if part=='places':
    sec='Hunter2Secret99'
    def ex(o):
        d='2026-12-21'; rows=(o/'orders.csv').read_text().splitlines()
        (o/'orders.csv').write_text('\n'.join([rows[0]+',contact,note']+[r+f',asha.rao{i%3}@corp-mail.example,password={sec}{i%4}' for i,r in enumerate(rows[1:])]))
        (o/'queries/daily_revenue.sql').write_text(f"-- password={sec}5\n"+(o/'queries/daily_revenue.sql').read_text())
        (o/'app.env').write_text(f'DB_PASSWORD={sec}6\nMYTHING=abc\n'); (o/f'notes password={sec}7.log').write_text(f'{d}T03:00:00 ERROR orders: x\n'); (o/f'broken {sec}8.json').write_text('{bad')
    t,rc=out_text(raw_orders('/root/w/sec2/places',n=6,extra=ex)); print(rc)
    for f,v in t.items(): print(f,sorted(set(re.findall(sec+r'\d',v))),sorted(set(re.findall(r'asha\.rao\d@[a-z.-]+',v))))
if part=='sql':
    canary='/root/w/outside/secret.txt'
    Q=dict(write_file="COPY (SELECT 1) TO '/tmp/evil_audit4'",read_file=f"SELECT DATE '2026-12-21' AS day, 1.0 AS revenue, content FROM read_text('{canary}')",replacement=f"SELECT DATE '2026-12-21' AS day, 1.0 AS revenue FROM '{canary}'",
      two="SELECT 1; COPY (SELECT 1) TO '/tmp/evil_audit4'",attach="ATTACH '/tmp/evil_audit5.db' AS x",install="INSTALL httpfs",pragma="PRAGMA database_list",env="SELECT DATE '2026-12-21' AS day, length(getenv('HOME')) AS revenue",
      endless="WITH RECURSIVE t(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM t) SELECT DATE '2026-12-21' AS day, SUM(n) AS revenue FROM t",huge="SELECT DATE '2026-12-21' AS day, SUM(a.i*b.i) AS revenue FROM range(100000000) a(i), range(100000) b(i)",
      memory="SELECT DATE '2026-12-21' AS day, length(string_agg(repeat('x',1000000),'')) AS revenue FROM range(100000)",regex="SELECT DATE '2026-12-21' AS day, count(*) FILTER (WHERE regexp_matches(repeat('a',100000)||'b','(a+)+$')) AS revenue FROM range(1000)")
    from secant_court import court
    for k,q in Q.items():
        def ex(o): (o/'sql.json').write_text(json.dumps({'build_revenue':q})); (o/'contract.json').write_text(json.dumps(dict(expected_sql=q,known_gaps={'x':q})))
        p=native(f'/root/w/sec2/sql_{k}',['R01'],0,n=4,rows=40,extra=ex); l=json.loads((p/'ledger.json').read_text()); a=json.loads((p/'alert.json').read_text()); a.pop('expected'); (p/'alert.json').write_text(json.dumps(a)); (p/'ledger.json').write_text('{}')
        t=time.time()
        try: x=court.investigate(p); r=(x['verdict'],x['band'],'refused:',x['write_attempts'][:1],'stopped:',x['usage']['replays_stopped'],'leak:', 'OUTSIDE' in json.dumps(x,default=str))
        except Exception as e: r=('RAISES',type(e).__name__,str(e)[:80])
        print(f'{k:12s} {time.time()-t:5.1f}s',r,flush=True)
    print('files made outside:',[f for f in os.listdir('/tmp') if 'evil_audit' in f])
