"""A handful of log lines that somebody picked, as JSON lines, with or without readings. python few.py <code> <first> <n>"""
import sys, random, json, tempfile
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
SV=["pay_api","cart_svc","geo_lookup","token_store","mail_relay","stock_db","price_feed","img_proxy","user_dir"]
KINDS=["own fatal, others call it","own fatal alone","own fatal and readings","quiet, one stray error","quiet, errors that passed","quiet, stray error and readings"]
def make(d,kind,seed):
    r=random.Random(f"{kind}{seed}"); d=Path(d); d.mkdir(parents=True); s=r.sample(SV,6); x,a,b=s[:3]; L=[]
    add=lambda m,sec,w,l,t: L.append(dict(time=f"2026-05-04T09:{m:02d}:{sec:02d}Z",service=w,level=l,msg=t))
    add(2,0,s[3],"INFO",r.choice(["config reloaded","scheduled cleanup done","certificate renewed"]))
    fatal=r.choice(["heap exhausted, process exits","cannot allocate a file handle","checksum mismatch in the write-ahead log, refusing to start","worker threads deadlocked"])
    if "fatal" in kind:
        add(20,1,x,r.choice(["FATAL","ERROR","CRITICAL"]),fatal)
        if "alone" not in kind: add(20,4,a,"ERROR",r.choice([f"call to {x} timed out",f"{x} unreachable",f"upstream {x} returned 503"])); add(20,6,b,"ERROR",r.choice(["request failed after 3 tries",f"no answer from {x}"]))
        else: add(20,9,a,"WARN","response time above 1 s")
        truth=x
    else:
        truth=None
        for i in range(r.randint(4,9)): add(4+3*i,r.randint(0,59),r.choice(s),"INFO",r.choice(["served 1200 requests","cache refreshed","health check ok","job queue empty"]))
        add(20,5,x,"ERROR",r.choice(["client closed the connection","invalid input: missing field name","one request timed out"]))
        if "passed" in kind: add(20,30,a,"WARN",f"retry to {x} succeeded"); add(21,0,x,"INFO","all checks pass"); add(22,0,b,"ERROR","invalid input: unknown currency"); L[:]=[l for l in L if l["level"]!="INFO" or r.random()<.5]
    L.sort(key=lambda l:l["time"]); (d/"logs.jsonl").write_text("\n".join(map(json.dumps,L))+"\n")
    if "readings" in kind:
        rows=["timestamp,service,metric,value"]
        for w in s:
            for m in range(40):
                hit=truth and m>=20 and w in (x,a,b); rows.append(f"2026-05-04T09:{m:02d}:00Z,{w},errors,{r.gauss(300 if hit else 2,5 if hit else .4):.2f}"); rows.append(f"2026-05-04T09:{m:02d}:00Z,{w},cpu,{r.gauss(30,2):.2f}")
        (d/"metrics.csv").write_text("\n".join(rows)+"\n")
    return truth
def one(a):
    code,k,s=a
    if code not in sys.path: sys.path.insert(0,code)
    from ingest.anything import read_any
    from secant_court.court import investigate
    with tempfile.TemporaryDirectory() as t:
        truth=make(t+"/i",k,s)
        try: read_any(Path(t+"/i"),Path(t+"/o")); p=investigate(t+"/o")
        except Exception as e: return k,s,truth,f"error {type(e).__name__}",None,truth is None
    root=p["root"] or ""
    return k,s,truth,root,p["band"],truth in root if truth else p["verdict"]!="LIKELY_CAUSE"
if __name__=="__main__":
    code,f,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
    with ProcessPoolExecutor(4) as ex: got=list(ex.map(one,[(code,k,f+i) for k in KINDS for i in range(n)]))
    for k in KINDS: g=[x for x in got if x[0]==k]; print(f"{k:32s} right {sum(x[5] for x in g)} of {len(g)} sure and wrong {sum(not x[5] and x[4] not in ('LOW',None) for x in g)}", Counter('truth' if x[5] and x[2] else x[3].split(':')[0] or 'nobody' for x in g).most_common(4))
