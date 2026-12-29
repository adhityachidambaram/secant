import sys; sys.path.insert(0,'/root/w/scripts'); from inter import *
F,L,s=eval(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3])
import tempfile
x=court.investigate(case(tempfile.mkdtemp()+'/c',F,[f'R{i:02d}' for i in range(L)],s))
print(x['verdict'],x['band'],x['confidence'],x['root'],'causes',x.get('causes'),'ref',x['reference'],'reported',x['incident']['reported'])
r=x['repair']; print('repair',{k:r[k] for k in ('status','members','value','residual','support','undecided','worlds_compared')}); print('expl',r['explanations'][:4])
for i,v in x['suspects'].items(): print(i,v['verdict'],{t:(o[0][:5],o[1][:150]) for t,o in v['tests'].items() if t in('T5','T8')})
print([c['text'][:250] for c in x['claims']])
