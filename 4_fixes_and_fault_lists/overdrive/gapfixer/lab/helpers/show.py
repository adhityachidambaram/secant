import sys,json; sys.path.insert(0,'/root/work/lab'); import score,world,fidel; score.use(sys.argv[1])
from secant_court.court import investigate
from secant_court import remedy
k=dict(fidel.KINDS[sys.argv[2]]); key=world.make('/tmp/sh',701,['freight'] if k['pick'] else [],k.get('agreed',()),quiet=('order',),tweak=k['tweak']); p=investigate('/tmp/sh')
print(p['verdict'],p['band'],p['outcome'],p['root'],p['others_confirmed'],'others',p['others_plausible']); r=p['repair'] or {}; print({x:r.get(x) for x in('status','basis','exact','value','residual','members')}); print('attr',p['attribution'])
print('claims'); [print(' -',c if isinstance(c,str) else c.get('text')) for c in p['claims']]
print('verification'); [print(' -',v) for v in p['verification']]
print('closure',p['closure']); pl=remedy.recommend('/tmp/sh',p); print(json.dumps(pl,indent=0)[:2500])
for s,x in p['suspects'].items(): print(s,x['verdict'],{a:b for a,b in x['tests'].items() if a in('T5','T8','T3')})
