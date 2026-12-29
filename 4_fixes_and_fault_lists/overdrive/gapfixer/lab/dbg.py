import sys,json,score,world,random
score.use('/root/work/fix8')
from secant_court.court import investigate
k,leg,seed=map(int,sys.argv[1:4])
rng=random.Random(seed*7919+k); names=rng.sample(sorted(world.FAULTS),k); taken={world.FAULTS[n][:2] for n in names}
ok=[n for n in sorted(world.AGREED) if world.AGREED[n][:2] not in taken]; ag=rng.sample(ok,min(leg,len(ok)))
key=world.make('/tmp/dbg',seed,names,ag); p=investigate('/tmp/dbg'); r=p['repair']; N=key['names']
print(sorted(names),ag,key['ledger'],key['observed'],r['status'],p['band'])
for e in r['explanations']: print(e['belief'],e['total'],sorted(N.get(x[7:],x) for x in e['undone']))
print({N.get(a[7:],a):v for a,v in r['support'].items()}); print(r['worlds_compared'])
for s,x in p['suspects'].items():
    if s.startswith('change') and N[s[7:]] in names and x['tests'].get('T5',[''])[0]!='SUPPORTS': print(N[s[7:]],x['tests'].get('T5'))
