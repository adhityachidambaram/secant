"""Outages told in a report that a person wrote. python notes.py <code> <open|held> <first> <n>"""
import sys, random, tempfile, json
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
KINDS=["changed part spoke first","changed part, others only","someone takes it","below speaks first","healthy with a harmless change","healthy, names others"]
SV=["pay-api","cart-svc","geo-lookup","token-store","mail-relay","stock-db","price-feed","img-proxy","user-dir","queue-hub"]
CH=dict(open=[("CHG-{n}","{i} deployed: {x} max connections 80 -> 8"),("REL-{n}","{i} rolled out to {x}: new client library"),("CFG-{n}","change {i}: {x} timeout 30s -> 2s")],
 held=[("PR #{n}","{i} merged: {x} cache size lowered from 4 GB to 512 MB"),("OPS-{n}","{i}: {x} moved to the new subnet, config updated"),("v3.{n}","{x} upgraded to {i}")])
BAD=dict(open=["pool exhausted, requests wait for a connection","lookup failed for 40% of the names","out of memory, worker restarted"],held=["workers killed by the kernel, heap full","certificate rejected by every peer","cannot reach its own disk, writes fail"])
CALL=dict(open=["{x} timed out","waiting on {x}","errors when calling {x}"],held=["no answer from {x} within 2 s","{x} unavailable, circuit open","requests to {x} fail"])
CH["fresh"]=[("MR-{n}","{i} shipped: {x} thread pool reduced from 64 to 4"),("CFG-{n}","{i} switched {x} to the standby region"),("PR-{n}","{i} released to {x}, drops an index")]
BAD["fresh"]=["index missing, every query scans the whole table","token has expired, 401 for all callers","heartbeat lost, leader election keeps restarting"]
CALL["fresh"]=["calls to {x} hang","{x} returned 503","{x} took 31 s to answer"]
CH["last"]=[("CHANGE-{n}","{i}: raised worker count on {x} from 4 to 64"),("RFC-{n}","{i} went live: {x} now uses the new schema"),("#{n}","{i} merged and deployed, {x} retry policy changed")]
BAD["last"]=["cannot parse the config, falling back to defaults","deadlock detected, transactions rolled back","disk is full, no more writes"]
CALL["last"]=["giving up on {x} after 3 tries","502 from {x}","cannot connect to {x}"]
TAKE=dict(fresh=["{y} is using 96 of 100 threads","throttled: {y} used up the daily quota"],last=["{y} holds 48 of 50 locks","the queue is full, 97% of the messages come from {y}"],open=["180 of 200 connections are held by {y}"],held=["{y} has opened 190 cursors, limit 200","91% of the read units used by {y}"])
HARM=["{x} footer text updated","{x} log level changed to info"]
TRY=["experiment: revert {i} on an isolated copy; errors go back to normal","replay without {i}: all requests succeed","we believe {z} is to blame"]
OK=dict(fresh=["called {x} 900 times, all answered","retry to {x} succeeded at once"],new=["{x} was slow for 4 s, then back to its usual 20 ms","connection to {x} dropped and restored within a second","traffic to {x} rises as every morning","{x} answers in 18 ms"])
CH["never"]=[("KB-{n}","{i} applied: {x} connection limit lowered to 5"),("HOTFIX-{n}","{i} deployed to {x}")]
BAD["never"]=["segmentation fault, core dumped","quota for writes is exceeded","NullPointerException in the handler"]
CALL["never"]=["{x}: 500 Internal Server Error","broken pipe while talking to {x}","{x} does not respond"]
TAKE["never"]=["{y} owns 30 of 32 workers","88% of the CPU time goes to {y}"]
OK["never"]=["{x} replied in 9 ms","{x} deployed without trouble","reading from {x} again after its restart"]
OK["held"]=OK["last"]=OK["open"]=OK["new"]
for d_ in (CH,BAD,CALL,TAKE): d_["new"]=d_["fresh"]
def make(d,kind,which,seed):
    r=random.Random(f"{kind}{which}{seed}"); d=Path(d); d.mkdir(parents=True); s=r.sample(SV,5); x,a,b,z=s[:4]; y=r.choice(["nightly-export","report-run","bulk-loader"]); L=[]; h=r.randint(1,20); base=h*60+r.randint(0,30)
    style=r.choice(["iso","clock","bullet"]); day="2026-12-20"
    say=lambda m,t: L.append((base+m,t))
    pat,text=r.choice(CH[which]); i=pat.format(n=r.randint(10,99)); ch=lambda who: text.format(i=i,x=who); logs=lambda who,t: f"{who} {r.choice(['logs','log'])}: {t}"
    pat2,text2=r.choice(CH[which]); i2=pat2.format(n=r.randint(100,199))
    say(-90, f"{i2} deployed: "+r.choice(HARM).format(x=z)); truth=None
    if kind.startswith("changed"):
        say(0,ch(x)); truth=[x,i]
        if "first" in kind: say(3,logs(x,r.choice(BAD[which])))
        say(5,logs(a,r.choice(CALL[which]).format(x=x))); say(6,logs(b,r.choice(CALL[which]).format(x=x)))
    elif kind.startswith("someone"): say(2,logs(x,r.choice(TAKE[which]).format(y=y))); say(4,logs(a,r.choice(CALL[which]).format(x=x))); say(5,logs(b,r.choice(CALL[which]).format(x=x))); truth=[y]
    elif kind.startswith("below"): say(2,logs(x,r.choice(BAD[which]))); say(4,logs(a,r.choice(CALL[which]).format(x=x))); say(5,logs(b,"request failed with 503")); truth=[x]
    elif "names" in kind: say(0,ch(x)); say(3,logs(x,"cache warm after restart, 99% hit rate")); say(5,logs(a,r.choice(OK[which]).format(x=x))); say(6,logs(b,r.choice(OK[which]).format(x=x)))
    else: say(0,ch(x)); say(4,logs(x,"all health checks pass, no errors")); say(6,logs(a,"served 1,200 requests, no failures"))
    if truth and r.random()<.7: say(30,r.choice(TRY).format(i=i,z=z))
    t=lambda m: f"{m//60%24:02d}:{m%60:02d}"
    rows=[f"{day}T{t(m)}:00Z {x_}" if style=="iso" else f"{t(m)}Z {x_}" if style=="clock" else f"- {t(m)} UTC: {x_}" for m,x_ in sorted(L)]
    (d/"incident.txt").write_text(f"Incident notes, {day}, times in UTC.\n"+"\n".join(rows)+"\n"); return truth
def one(a):
    code,k,w,s=a
    if code not in sys.path: sys.path.insert(0,code)
    from ingest.anything import read_any
    from secant_court.court import investigate
    with tempfile.TemporaryDirectory() as t:
        truth=make(t+"/i",k,w,s)
        try: read_any(Path(t+"/i"),Path(t+"/o")); p=investigate(t+"/o")
        except Exception as e: return k,s,truth,f"error {type(e).__name__} {e}"[:80],None,truth is None and "nothing" in str(e)
    root=p["root"] or ""; norm=lambda v: v.lower().replace("#","").replace(" ","").replace("-","").replace("_","")
    return k,s,truth,root,p["band"],any(norm(v) in norm(root) for v in truth) if truth else (not root or p["verdict"] in ("INSUFFICIENT_EVIDENCE","FALSE_ALARM","NO_INCIDENT"))
if __name__=="__main__":
    code,w,f,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
    with ProcessPoolExecutor(4) as ex: got=list(ex.map(one,[(code,k,w,f+i) for k in KINDS for i in range(n)]))
    for k in KINDS: g=[x for x in got if x[0]==k]; print(f"{k:32s} right {sum(x[5] for x in g)} of {len(g)} sure and wrong {sum(not x[5] and x[4] not in ('LOW',None) for x in g)}", Counter('truth' if x[5] and x[2] else x[3][:28] or 'nobody' for x in g).most_common(4))
