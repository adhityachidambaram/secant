import json,sys,collections as C
t=open(sys.argv[1]).read(); i=t.index('"traces"'); i=t.index('{',i)+1; d=json.JSONDecoder(strict=False); n=0; h=C.Counter(); sp=0; st=C.Counter(); kinds=C.Counter(); ref=C.Counter()
while True:
    while t[i] in ' ,\n\r\t': i+=1
    if t[i]=='}': break
    _,i=d.raw_decode(t,i); i=t.index('{',i); x,i=d.raw_decode(t,i); n+=1
    a=min(s['startTime'] for s in x['spans']); h[a//60_000_000]+=1; sp+=len(x['spans'])
    if n%50==0:
        for s in x['spans']:
            tg={k['key']:k['value'] for k in s['tags']}; k=(x['processes'][s['processID']]['serviceName'],tg.get('span.kind')); st[(k,tg.get('http.response.status_code'),tg.get('error'),tg.get('otel.status_code'))]+=1; ref[len(s['references'])]+=1
            if k[1]!='server' and st[(k,'seen')]<1: st[(k,'seen')]+=1; print(json.dumps(tg)[:500])
print(n,sp); m=min(h); print([(k-m,v) for k,v in sorted(h.items())],m*60); print(st,ref); print(json.dumps(x['processes'])[:300])
