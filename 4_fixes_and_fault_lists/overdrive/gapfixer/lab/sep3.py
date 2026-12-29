"""Outages told in separate files of many forms (logs, changes, alert, map, notes), and the same as one note. python sep.py <old> <new> <first> <n>: every case that <old> had right and <new> has not"""
import sys, random, json, tempfile, subprocess, csv, io
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
SV=["payments","checkout","inventory","search","auth","notifications","catalog","shipping","billing","gateway","ledger","profile","quota","session"]
CH=[("config","max_connections","{x}: max_connections 200 -> 20","too many connections: max_connections limit 20 reached"),("config","timeout_ms","{x} timeout_ms lowered from 5000 to 200","deadline of 200 ms exceeded (timeout_ms)"),
 ("deploy","2.8.1","{x} release 2.8.1","NullPointerException at OrderMapper.java:88"),("deploy","build 5512","deploy {x} build 5512","unhandled exception: missing field currency"),("flag","fast_path","feature flag fast_path enabled for {x}","fast_path: index out of range"),
 ("secret","api key","rotated API key of {x}","401 Unauthorized: invalid api key"),("infra","memory limit","{x} memory limit 2Gi -> 512Mi","OOMKilled, container restarted"),("cert","certificate","{x} certificate replaced","TLS handshake failed: certificate signed by unknown authority")]
HARM=[("docs","{y} readme updated"),("config","{y} log level info to debug"),("deploy","{y} dashboard color changed"),("chore","bump test dependencies in {y}")]
CALL=["call to {x} failed","{x}: 503 Service Unavailable","timeout waiting for {x}","request to {x} refused"]; BLIND=["upstream error 502","request failed after 3 retries","dependency unavailable"]
OK=["GET /v1/items 200 12ms","health ok","job queue empty","cache hit ratio 0.97","connection pool 14/200"]; ODD=["retry 1/3 ok","slow query 310 ms","GC pause 120 ms"]; STRAY=["client closed connection early","invalid request: missing id","one request timed out"]
KINDS=["own+callers","own only","callers only","callers blind","own, change without service","own, no change","healthy","healthy, stray","healthy, odd"]
def make(d,kind,seed,note):
    r=random.Random(f"{kind}{seed}"); d=Path(d); d.mkdir(parents=True); sfx=r.choice(["","-service","-api","_svc"]); s=[a+sfx for a in r.sample(SV,r.randint(4,7))]; x,a,b,y=s[:4]; t0=r.randint(3,20)*3600+r.randint(0,3000); L=[]; sick=not kind.startswith("healthy")
    k,key,title,err=r.choice(CH); at=lambda t: f"2026-09-{17}T{t//3600:02d}:{t//60%60:02d}:{t%60:02d}Z"
    for i in range(r.choice([80,150,260])): L.append((t0-r.randint(60,5400),r.choice(s),"INFO",r.choice(OK)))
    for i in range(r.randint(0,6)): L.append((t0+r.randint(0,600),r.choice(s[3:]) if sick else r.choice(s),"INFO",r.choice(OK)))
    if sick:
        if kind.startswith("own"):
            for i in range(r.randint(1,3)): L.append((t0+40*i,x,r.choice(["ERROR","ERROR","FATAL"]),err))
        if kind!="own only":
            for c in (a,b)[:r.randint(1,2)]:
                for i in range(r.randint(1,3)): L.append((t0+15+50*i+r.randint(0,20),c,"ERROR",r.choice(BLIND if "blind" in kind else CALL).format(x=x)))
    elif "stray" in kind: L.append((t0+90,r.choice(s),"ERROR",r.choice(STRAY)))
    elif "odd" in kind: L+=[(t0+60*i,r.choice(s),"WARN",r.choice(ODD)) for i in range(3)]
    if not L: L.append((t0+5,a,"INFO",OK[0]))
    L.sort(); hk,ht=r.choice(HARM); C=[dict(id=f"CH-{r.randint(100,400)}",at=at(t0-r.randint(7200,10000)),service=y,kind=hk,summary=ht.format(y=y))]; truth=[x] if sick else None
    if "no change" not in kind:
        C.append(dict(id=f"CH-{r.randint(500,900)}",at=at(t0-r.randint(60,900)),service=x,kind=k,summary=title.format(x=x)))
        if sick: truth.append(C[-1]["id"])
    if "without service" in kind: C=[{k_:v for k_,v in c.items() if k_!="service"} for c in C]
    alert=dict(id="INC-7",title=r.choice([f"{a} error rate high",f"5xx on {a}","customers cannot check out","availability below target"]),fired_at=at(t0+420)) if r.random()<.7 else None
    if note:
        out=[f"Incident of 2026-09-17, times in UTC",""]+([f"Alert {alert['fired_at'][11:16]}Z: {alert['title']}"] if alert else [])
        out+=[v for _,v in sorted([(c["at"],f"{c['at'][11:16]}Z {c['id']} {c['kind']}: {c['summary']}") for c in C]+[(at(t),f"{at(t)[11:19]}Z {w} logs: {m}") for t,w,l,m in L if l!="INFO" or r.random()<.4])]
        (d/"incident.md").write_text("\n".join(out)+"\n"); return truth
    f=r.choice(["jsonl","text","bracket","csv","per service"]); g=r.choice([("ts","service","level","msg"),("timestamp","app","severity","message"),("time","component","level","text")])
    if f=="jsonl": (d/"logs.jsonl").write_text("\n".join(json.dumps(dict(zip(g,(at(t),w,l,m)))) for t,w,l,m in L)+"\n")
    elif f=="text": (d/"service.log").write_text("\n".join(f"{at(t)} {l} {w} {m}" for t,w,l,m in L)+"\n")
    elif f=="bracket": (d/"all.log").write_text("\n".join(f"{at(t)} [{w}] {l}: {m}" for t,w,l,m in L)+"\n")
    elif f=="csv": o=io.StringIO(); q=csv.writer(o); q.writerow(g); q.writerows((at(t),w,l,m) for t,w,l,m in L); (d/"logs.csv").write_text(o.getvalue())
    else:
        (d/"logs").mkdir(); by=defaultdict(list)
        for t,w,l,m in L: by[w].append(f"{at(t)} {l} {m}")
        for w,v in by.items(): (d/"logs"/f"{w}.log").write_text("\n".join(v)+"\n")
    f=r.choice(["json","json","csv","md"])
    if f=="json": (d/"changes.json").write_text(json.dumps(C,indent=1))
    elif f=="csv": o=io.StringIO(); q=csv.DictWriter(o,C[0]); q.writeheader(); q.writerows(C); (d/"changes.csv").write_text(o.getvalue())
    else: (d/"changes.md").write_text("| "+" | ".join(C[0])+" |\n|"+"---|"*len(C[0])+"\n"+"\n".join("| "+" | ".join(c.values())+" |" for c in C)+"\n")
    if alert: (d/"alert.json").write_text(json.dumps(alert))
    if r.random()<.5: (d/"services.json").write_text(json.dumps({"services":[dict(name=v,depends_on=[x] if v in (a,b) else []) for v in s]}))
    return truth
def one(q):
    code,k,s,note=q
    if code not in sys.path: sys.path.insert(0,code)
    from ingest.anything import read_any
    from secant_court.court import investigate
    with tempfile.TemporaryDirectory() as t:
        truth=make(t+"/i",k,s,note)
        try: read_any(Path(t+"/i"),Path(t+"/o")); p=investigate(t+"/o")
        except Exception as e: return k,s,note,truth,f"error {type(e).__name__}",None,truth is None and "NotAn" in type(e).__name__
    root=(p["root"] or "") if p["verdict"]=="LIKELY_CAUSE" else ""
    return k,s,note,truth,root,p["band"],any(v in root for v in truth) if truth else not root
def run(code,f,n):
    out=subprocess.run([sys.executable,__file__,"-",code,str(f),str(n)],capture_output=True,text=True).stdout; return json.loads(out)
if __name__=="__main__":
    old,new,f,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
    if old=="-":
        with ProcessPoolExecutor(4) as ex: print(json.dumps(list(ex.map(one,[(new,k,f+i,note) for note in (False,True) for k in KINDS for i in range(n)],chunksize=4))))
    else:
        A,B=run(old,f,n),run(new,f,n); json.dump([A,B],open("/tmp/sep.json","w"))
        for note in (False,True):
            print("ONE NOTE" if note else "SEPARATE FILES")
            for k in KINDS:
                p=[(a,b) for a,b in zip(A,B) if a[0]==k and a[2]==note]; print(f"  {k:28s} old {sum(a[6] for a,_ in p):2d} new {sum(b[6] for _,b in p):2d} of {len(p)}  lost {sum(a[6] and not b[6] for a,b in p)}  gained {sum(b[6] and not a[6] for a,b in p)}  sure and wrong {sum(not a[6] and a[5] not in ('LOW',None) for a,_ in p)} {sum(not b[6] and b[5] not in ('LOW',None) for _,b in p)}", Counter(b[4].split(':')[0] or 'nobody' for _,b in p if not b[6]).most_common(3))
