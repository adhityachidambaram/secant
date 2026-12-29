"""F3 again: quiet-day faults with BOTH the ledger's own history and a true-sounding note about the ledger."""
import sys,json,shutil,collections; from pathlib import Path
sys.path.insert(0,'/root/w/repo4')
from secant_court import court,observe
DW=Path('/root/w/dw'); T=collections.Counter()
for p in sorted(Path('/root/w/o4/quiet').iterdir()):
    k=json.loads((DW/(p.name+'.key.json')).read_text()); al=json.loads((p/'alert.json').read_text()); day=al['day']
    q=Path('/root/w/o4/both')/p.name; shutil.rmtree(q,ignore_errors=True); shutil.copytree(p,q)
    import re
    # rebuild ledger history the way ledger_checks does
    from secant_court.bundle import Bundle; from secant_court.replay import final_job,run_sql
    with Bundle(DW/p.name) as b:
        last=final_job(b); past=sorted({r['day'] for r in b.runs if r['day']<day})[-14:]; hist={d:round(v,2) for d in past if (v:=run_sql(b,b.sql[last],d)[0]) is not None}
    (q/'ledger.json').write_text(json.dumps({**hist,day:al['expected']}))
    base=[l for l in (q/'logs.jsonl').read_text().splitlines() if 'card_gateway' not in l]
    for on in (True,False):
        observe.LEDGER_DOUBT=on
        (q/'logs.jsonl').write_text('\n'.join(base+[json.dumps(dict(ts=f'{day}T02:05:00',node='finance_close',level='WARN',msg=f'finance ledger for {day} is still closing: 2 of 5 settlement batches not posted'))])+'\n')
        a=court.investigate(q); r='right' if a['root']==k['cause'] else 'closed' if a['verdict']=='FALSE_ALARM' else 'cannot tell' if not a['root'] else 'other'
        T[on,r,a['band']]+=1; print(p.name,on,a['verdict'],a['root'],a['band'],a.get('outcome'),k['cause'])
for x,n in sorted(T.items(),key=str): print(n,x)
