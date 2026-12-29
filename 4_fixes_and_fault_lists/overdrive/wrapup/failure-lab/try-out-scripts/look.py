import sys,json; sys.path.insert(0,'/root/lab')
from pathlib import Path
from lab.score import *
root=Path(sys.argv[1]); kinds=sys.argv[2:]
sys.path.insert(0,'/root/work/r7')
from secant_court import court
for f in sorted((root/'truth').iterdir()):
    t=json.loads(f.read_text())
    if t['kind'] in kinds and t['seed'] in (1,2):
        a=court.investigate(root/'evidence'/t['id'])
        print('##',t['kind'],[c['node'] for c in t['causes']],a['root'],a['band'],a['confidence'],a['root_summary'])
        for k,s in a['suspects'].items(): print('   ',k,s['verdict'],{x:y[1][:110] for x,y in s['tests'].items()})
        print('   ref',a['reference'],a['closure'])
