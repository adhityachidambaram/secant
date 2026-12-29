import sys,json,score,world,random
score.use('/root/work/fix8')
from secant_court.court import investigate
k,leg,seed=map(int,sys.argv[1:4]); noise=float(sys.argv[4]) if len(sys.argv)>4 else 0
rng=random.Random(seed*7919+k); names=rng.sample(sorted(world.FAULTS),k); taken={world.FAULTS[n][:2] for n in names}
ok=[n for n in sorted(world.AGREED) if world.AGREED[n][:2] not in taken]; ag=rng.sample(ok,min(leg,len(ok)))
key=world.make('/tmp/dbg2',seed,names,ag,noise=noise); p=investigate('/tmp/dbg2'); N=key['names']
r=p['repair']; print(p['band'],p['verdict'],p['outcome'],r['status'],r['value'],r['residual'],key['ledger'],key['observed'])
print('members',[N.get(x[7:],x) for x in r['members']],'undecided',[N.get(x[7:],x) for x in r['undecided']])
print(json.dumps(p['closure'],indent=1)); print(p.get('summary')); print(p['others_confirmed'],p['others_plausible']); print(json.dumps(p['next_checks'])[:600])
