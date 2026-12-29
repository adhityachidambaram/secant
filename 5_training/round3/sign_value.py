"""How far each single sign can be trusted on real systems: when it fires, does its strongest service happen to be the sick one? And how often does it fire with nothing wrong?"""
import json, pickle, sys
from collections import defaultdict
from pathlib import Path
from atlas import load
H=Path.home()
SETS={"TeaStore":[f for f in sorted((H/"data/final/teastore").iterdir()) if f.is_dir()],"PetShop":[f for f in sorted((H/"data/r3/petall").iterdir())],"Social":[f for f in sorted((H/"data/final2/real").glob("social*"))]}
def firing(out):
    """sign -> {service: size}, only where it is there"""
    s=defaultdict(dict)
    for n,v in out.items():
        for m in ("latency-avg","latency-50","latency-90","latency-95","latency-99","error","T.time","cpu","throttled","diskio","mem"):
            if m in v and v[m][0]>6: s[m+" up"][n]=v[m][0]
        if "mem" in v and v["mem"][2]>0 and v["mem"][3]<0.8*v["mem"][2]: s["memory fell by a fifth or more"][n]=v["mem"][2]/max(v["mem"][3],1)
        if "T.rate" in v and v["T.rate"][2]>.02 and v["T.rate"][3]<.25*v["T.rate"][2]: s["requests fell to a quarter or less"][n]=v["T.rate"][2]/max(v["T.rate"][3],1e-3)
        if "T.rate" in v and v["T.rate"][2]<=.005 and v["T.rate"][3]>.05: s["came from nowhere"][n]=v["T.rate"][3]
        if v.get("T.fail",(0,)*5)[3]>.05+v.get("T.fail",(0,)*5)[2]: s["its requests fail"][n]=v["T.fail"][3]
        if "workload" in v and v["workload"][2]>=5 and v["workload"][3]<.25*v["workload"][2]: s["load fell to a quarter or less"][n]=v["workload"][2]/max(v["workload"][3],.1)
        if "workload" in v and v["workload"][0]>6: s["load up"][n]=v["workload"][0]
    m,q=s.get("memory fell by a fifth or more",{}),s.get("requests fell to a quarter or less",{})
    s["memory fell and requests fell"]={n:m[n] for n in m if n in q}
    s["held back or processor up, no requests of its own"]={n:max(v.get("throttled",(0,))[0],v.get("cpu",(0,))[0]) for n,v in out.items() if "T.rate" not in v and "workload" not in v and max(v.get("throttled",(0,))[0],v.get("cpu",(0,))[0])>20}
    return {k:v for k,v in s.items() if v}
for sysname,files in SETS.items():
    T=defaultdict(lambda:[0,0,0,0]); no=nh=0
    for f in files:
        t,out=load(f); right=(t.get("expect") or {}).get("services") or [x for x in (t["node"],*t["also"]) if x]; no+=bool(right); nh+=not right
        for k,v in firing(out).items():
            top=max(v,key=v.get)
            if right: T[k][0]+=1; T[k][1]+=top in right; T[k][2]+=any(r in v for r in right)
            else: T[k][3]+=1
    print(f"\n### {sysname}: {no} outages, {nh} quiet stretches\n\n| Sign | Seen in outages | Strongest at the sick service | Seen at the sick service at all | Seen in quiet stretches |\n|---|--:|--:|--:|--:|")
    for k,x in sorted(T.items(),key=lambda a:-a[1][1]): print(f"| {k} | {x[0]} | {x[1]} | {x[2]} | {x[3]} |")
