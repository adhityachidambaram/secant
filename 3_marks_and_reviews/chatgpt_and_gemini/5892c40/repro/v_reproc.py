"""Gemini C-01, NF-02: an unrelated 'reprocessed' line on a calm day, and on a day whose ledger is unfinished."""
import sys,json,shutil,tempfile,collections; sys.path.insert(0,'/root/w/repo6'); from pathlib import Path; from secant_court import court
T=collections.Counter()
for q in sorted(Path('/root/w/o6/claims').glob('*__refunds')):
    al=json.loads((q/'alert.json').read_text()); day=al['day']; led=json.loads((q/'ledger.json').read_text())
    for tag,cut,msgs in (('calm + line',1,['r']),('ledger 40% short, still closing',.6,['l']),('ledger 40% short, still closing + line',.6,['l','r'])):
        p=Path(tempfile.mkdtemp())/q.name; shutil.copytree(q,p); l=dict(led); l[day]=round(l[day]*cut,2); (p/'ledger.json').write_text(json.dumps(l)); a=dict(al); 
        if 'expected' in a: a['expected']=l[day]
        (p/'alert.json').write_text(json.dumps(a))
        M=dict(r=dict(ts=day+'T05:00:00',node='archiver',level='INFO',msg='Successfully reprocessed historical partition for backfill'),l=dict(ts=day+'T06:00:00',node='ledger-feed',level='INFO',msg='ledger for the day is still closing'))
        with (p/'logs.jsonl').open('a') as f:
            for m in msgs: f.write('\n'+json.dumps(M[m]))
        r=court.investigate(p); T[tag,r['verdict'],str(r.get('outcome')),(r['root'] or '-').split(':')[0],r['band']]+=1
for x,n in sorted(T.items()): print('T',n,x)
