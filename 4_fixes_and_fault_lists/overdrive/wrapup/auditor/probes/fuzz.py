"""Broken files: every file of an ordinary incident cut, garbled or emptied. Counts how the run ends. fuzz.py <first seed> <n>"""
import sys; sys.path.insert(0,'/root/w/scripts'); from mk import *
import shutil,signal,collections,tempfile,time,io,contextlib,traceback,logging
logging.disable(logging.CRITICAL)
from agent.graph import run_secant
from tools.evidence_folder import load_bundle,UnreadableBundle
from report.html_renderer import render_approval_html
class T(Exception): pass
def al(*a): raise T()
signal.signal(signal.SIGALRM,al)
a,n=int(sys.argv[1]),int(sys.argv[2]); c=collections.Counter(); bad=[]
base={'raw':raw_orders(tempfile.mkdtemp()+'/r',n=9,report_factor=.8),'svc':services(tempfile.mkdtemp()+'/s'),'native':fresh(tempfile.mkdtemp()+'/n')}
shutil.copytree('/root/w/repo/bundles/full_02_schema_change',base['native'],dirs_exist_ok=True)
JUNK=['null','[]','{}','""','[null]','[[]]','{"a":null}','NaN','-1','[1,2]','{"id":{}}']
VAL=[None,{},[],-1,1e308,'NaN','',True,'0001-01-01T00:00:00+05:00','9999-99-99',['x'],{'a':1},'\x00','٣','💥']
def hurt(v,r):
    if isinstance(v,dict) and v:
        k=r.choice(list(v)); v=dict(v); v[k]=hurt(v[k],r) if r.random()<.6 and isinstance(v[k],(dict,list)) else r.choice(VAL); return v
    if isinstance(v,list) and v: i=r.randrange(len(v)); v=list(v); v[i]=hurt(v[i],r) if r.random()<.8 else r.choice(VAL); return v
    return r.choice(VAL)
for s in range(a,a+n):
    r=random.Random(s); kind=r.choice(list(base)); d=pathlib.Path(tempfile.mkdtemp())/'c'; shutil.copytree(base[kind],d); did=[]
    for _ in range(r.choice([1,1,2,3])):
        f=r.choice([x for x in d.rglob('*') if x.is_file()]); b=f.read_bytes(); way=r.choice(['cut','flip','empty','junk','value','value','value','dup','rows'])
        if way=='cut': b=b[:r.randrange(len(b)+1)]
        elif way=='flip': b=bytearray(b); [b.__setitem__(r.randrange(len(b)),r.randrange(256)) for _ in range(min(len(b),r.choice([1,20,300]))) if b]; b=bytes(b)
        elif way=='empty': b=b''
        elif way=='junk': b=r.choice(JUNK).encode()
        elif way=='dup': b=b+b
        elif way=='rows': L=b.split(b'\n'); r.shuffle(L); b=b'\n'.join(L)
        elif way=='value':
            try: b=json.dumps(hurt(json.loads(b),r)).encode()
            except Exception:
                L=b.split(b'\n'); i=r.randrange(len(L)); p=L[i].split(b','); p[r.randrange(len(p))]=str(r.choice(VAL)).encode('utf-8','replace'); L[i]=b','.join(p); b=b'\n'.join(L)
        f.write_bytes(b); did.append(f'{f.name}:{way}')
    signal.alarm(20)
    try:
        with contextlib.redirect_stderr(io.StringIO()): k,t,st=run_secant(load_bundle(d)); render_approval_html(k,st.evidence_store)
        v=(k.court or {}); e=v.get('verdict'); 
        if e=='NOT_RUN': bad.append((s,kind,did,'Court did not run',v.get('error')))
    except (UnreadableBundle,) as x: e='refused in plain words'
    except T: e='over 20 s'; bad.append((s,kind,did,e))
    except BaseException as x: e=f'CRASH {type(x).__name__}'; tb=traceback.extract_tb(x.__traceback__)[-1]; bad.append((s,kind,did,e,f'{tb.filename[-40:]}:{tb.lineno}',str(x)[:80]))
    signal.alarm(0); c[e]+=1; shutil.rmtree(d,ignore_errors=True)
print(dict(c)); [print(b) for b in bad]
