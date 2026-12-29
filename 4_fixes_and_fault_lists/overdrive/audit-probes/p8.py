"""Service incidents: counters, late files, logs cut, names; each compared with the plain case."""
import sys; sys.path.insert(0,'/root/w/scripts'); from mk import *
B='/root/w/b8/'
def prom(o,label=True,fault_err=True,counters=True):
    """Readings only: error counters by code. payments starts to answer 500; web has far more traffic."""
    L=['# TYPE http_requests_total counter']; r=random.Random(3); c={}
    rate=dict(web=400,cart=150,payments=60,bank=60,search=80)
    for k in range(180):
        t=T0+k*30; f=t>=T0+3600
        for s,x in rate.items():
            bad=x*0.5 if (s=='payments' and f) else (x*0.02)
            c[s,'200']=c.get((s,'200'),0)+x-bad; c[s,'500']=c.get((s,'500'),0)+bad
            for code in ('500','200'):
                L.append(f'http_requests_total{{service="{s}",code="{code}"}} {c[s,code] if counters else (bad if code=="500" else x-bad):.1f} {int(t*1000)}')
    (o/'metrics.prom').write_text('\n'.join(L)+'\n')
def only(o,keep):
    for f in o.iterdir():
        if f.name not in keep: f.unlink()
o=services(B+'prom_counters'); prom(o); only(o,('metrics.prom','alert.json'))
o=services(B+'prom_gauges'); prom(o,counters=False); only(o,('metrics.prom','alert.json'))
o=services(B+'status_words')
t=[json.loads(x) for x in (o/'traces.jsonl').read_text().splitlines()]
for x in t: x['status']='ERROR' if x.pop('status_code')>=500 else 'OK'
(o/'traces.jsonl').write_text('\n'.join(map(json.dumps,t))); only(o,('traces.jsonl','alert.json'))
o=services(B+'status_numbers'); only(o,('traces.jsonl','alert.json'))
o=services(B+'ist_logs'); (o/'app.log').write_text('\n'.join(f'{dt.datetime.fromtimestamp(dt.datetime.fromisoformat(l[:19]+"+00:00").timestamp()+19800,dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")} IST{l[20:]}' for l in (o/'app.log').read_text().splitlines()))
o=services(B+'logs_only'); only(o,('app.log','alert.json'))
o=services(B+'logs_only_20k',log_scale=20000); only(o,('app.log','alert.json'))
