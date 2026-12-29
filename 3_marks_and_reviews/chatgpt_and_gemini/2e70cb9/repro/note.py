import sys,json; sys.path.insert(0,'/root/w/repo')
from pathlib import Path
from secant_court import court
from secant_court.bundle import Bundle
for n in ('0028','0030','0032','0034'):
    p=next(Path('/root/w/quiet').glob(n+'_*')); al=json.loads((p/'alert.json').read_text()); day=al['day']
    for node,lv,msg,ts in (('card_gateway','INFO','settlement service: 3 pending retries for card batch 18, all delivered',f'{day}T02:05:00'),
                     ('card_gateway','INFO','settlement service: 3 pending retries for card batch 18, all delivered',al['fired_at'][:19].replace(day,str(day)))):
        base=[l for l in (p/'logs.jsonl').read_text().splitlines() if 'card_gateway' not in l]
        (p/'logs.jsonl').write_text('\n'.join(base+[json.dumps(dict(ts=ts,node=node,level=lv,msg=msg))])+'\n')
        a=court.investigate(p); print(n,ts,a['verdict'],a['root'],a['band'],a.get('outcome'),a['severity'],str(a.get('why'))[:330])
        with Bundle(p) as b: print('   log seen:',any('card batch' in e['msg'] for e in b.logs))
