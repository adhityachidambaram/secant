"""An outage told in a few service log lines and a list of changes, no readings. python thin.py <code,code..> <open|held> <first> <n>"""
import sys, random, json, tempfile, subprocess, csv, io
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
SV=["payments","checkout","inventory","search","auth","notifications","catalog","shipping","billing","gateway"]
KINDS=["change to the sick one","change to the sick one, only callers write","no change fits","healthy, chatter","healthy, stray error","healthy, busy with warnings"]
W=dict(open=dict(ch=[("deploy","{x} 4.2.0 rolled out"),("config","{x}: pool size 50 -> 5"),("config","{x} timeout 3000 ms -> 300 ms")],own=["connection pool exhausted after 5 connections","OutOfMemoryError: Java heap space","failed to parse config value"],call=["timeout calling {x}","{x} returned 503","connection refused by {x}"],
  harm=[("deploy","{y} docs updated"),("config","{y}: log level info -> debug")],ok=["request served in 21 ms","health check passed","cache refreshed"],warn=["slow request 900 ms","retry 1 of 3 succeeded"],stray=["client sent an invalid id","one request timed out"]),
 held=dict(ch=[("release","ship {x} build 8841"),("setting","{x} max threads lowered from 200 to 20"),("migration","{x} table orders gets a new column")],own=["no free worker thread, request rejected","null pointer in the order handler","column orders.region does not exist"],call=["{x} did not answer in 2 s","502 from {x}","circuit to {x} is open"],
  harm=[("release","{y} translation files"),("setting","{y} banner color changed")],ok=["200 OK 14 ms","heartbeat","batch of 40 messages delivered"],warn=["GC pause 180 ms","queue length 12"],stray=["bad request: empty body","upload cancelled"]))
def make(d,kind,which,seed):
    r=random.Random(f"{kind}{which}{seed}"); w=W[which]; d=Path(d); d.mkdir(parents=True); s=r.sample(SV,r.randint(4,6)); sfx=r.choice(["","-service","-svc"]); s=[a+sfx for a in s]; x,a,b,y=s[:4]; L=[]; t0=13*60+r.randint(0,40)
    add=lambda m,who,l,t: L.append((m*60+r.randint(0,59),who,l,t)); before=r.choice([0,3,8,20])
    for i in range(before): add(t0-r.randint(3,50),r.choice(s),"INFO",r.choice(w["ok"]))
    ch=[(t0-r.randint(120,400),y,*[v.format(y=y) for v in r.choice(w["harm"])])]; truth=None
    if kind.startswith("healthy"):
        ch.append((t0-r.randint(5,20),x,*[v.format(x=x) for v in r.choice(w["ch"])]))
        for i in range(r.randint(4,12)): add(t0+r.randint(0,15),r.choice(s),"INFO",r.choice(w["ok"]))
        if "stray" in kind: add(t0+4,r.choice(s),"ERROR",r.choice(w["stray"]))
        if "warn" in kind:
            for i in range(3): add(t0+2+3*i,r.choice(s),"WARN",r.choice(w["warn"]))
    else:
        truth=[x]
        if kind.startswith("change"): cid=len(ch); ch.append((t0-r.randint(1,9),x,*[v.format(x=x) for v in r.choice(w["ch"])]))
        if "only callers" not in kind:
            for i in range(r.randint(1,4)): add(t0+i,x,"ERROR",r.choice(w["own"]))
        for c in (a,b):
            for i in range(r.randint(1,3)): add(t0+1+i,c,"ERROR",r.choice(w["call"]).format(x=x))
        for i in range(r.randint(0,3)): add(t0+r.randint(0,6),y,"INFO",r.choice(w["ok"]))
    L.sort(); at=lambda sec: f"2026-11-14T{sec//3600:02d}:{sec//60%60:02d}:{sec%60:02d}Z"; form=r.choice(["jsonl","text"])
    if form=="jsonl": (d/"logs.jsonl").write_text("\n".join(json.dumps(dict(timestamp=at(t),service=n,level=l,message=m)) for t,n,l,m in L)+"\n")
    else: (d/"app.log").write_text("\n".join(f"{at(t)} {l} {n} {m}" for t,n,l,m in L)+"\n")
    C=[dict(id=f"c-{100+i}",time=at(m*60),service=n,type=k,description=t) for i,(m,n,k,t) in enumerate(sorted(ch))]
    if truth and kind.startswith("change"): truth.append(next(c["id"] for c in C if c["service"]==x))
    if r.random()<.7: (d/"changes.json").write_text(json.dumps(C,indent=1))
    else:
        f=io.StringIO(); q=csv.DictWriter(f,C[0]); q.writeheader(); q.writerows(C); (d/"changes.csv").write_text(f.getvalue())
    if r.random()<.5: (d/"alert.json").write_text(json.dumps(dict(title=r.choice([f"errors on {a}","elevated error rate","customers report failures"]),time=at((t0+6)*60),severity="critical")))
    return truth
def one(a):
    code,k,w,s=a
    if code not in sys.path: sys.path.insert(0,code)
    from ingest.anything import read_any
    from secant_court.court import investigate
    with tempfile.TemporaryDirectory() as t:
        truth=make(t+"/i",k,w,s)
        try: read_any(Path(t+"/i"),Path(t+"/o")); p=investigate(t+"/o")
        except Exception as e: return k,s,truth,f"error {type(e).__name__}",None,truth is None and "NotAn" in type(e).__name__
    root=p["root"] or ""
    ok=any(v in root for v in truth) if truth else p["verdict"]!="LIKELY_CAUSE"
    return k,s,truth,root if p["verdict"]=="LIKELY_CAUSE" else "",p["band"],ok and (p["verdict"]=="LIKELY_CAUSE" or not truth)
if __name__=="__main__":
    codes,w,f,n=sys.argv[1].split(","),sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
    if len(codes)>1:
        for c in codes: print("==",Path(c).name); print(subprocess.run([sys.executable,__file__,c,w,str(f),str(n)],capture_output=True,text=True).stdout,end="")
    else:
        with ProcessPoolExecutor(4) as ex: got=list(ex.map(one,[(codes[0],k,w,f+i) for k in KINDS for i in range(n)]))
        json.dump(got,open(f"/tmp/thin_{Path(codes[0]).name}_{w}.json","w"))
        for k in KINDS: g=[x for x in got if x[0]==k]; print(f"{k:42s} right {sum(x[5] for x in g):2d} of {len(g)} sure wrong {sum(not x[5] and x[4] not in ('LOW',None) for x in g)}", Counter('truth' if x[5] and x[2] else x[3].split(':')[0] or 'nobody' for x in g).most_common(4))
