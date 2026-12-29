import sys,json,shutil,time; from pathlib import Path
from decimal import Decimal
sys.path.insert(0,'/root/w/repo')
from secant_court import court,observe
from secant_court.bundle import Bundle
from secant_court.case import Case
from secant_court.replay import rebuild,day_total,final_job
q=Path('/root/w/quiet/0032_classes'); p=Path('/root/w/nextday'); shutil.rmtree(p,ignore_errors=True); shutil.copytree(q,p)
al=json.loads((p/'alert.json').read_text()); base=[l for l in (p/'logs.jsonl').read_text().splitlines() if 'card_gateway' not in l]
for ts in ('2026-12-22T09:00:00','2026-12-28T09:00:00'):
    (p/'logs.jsonl').write_text('\n'.join(base+[json.dumps(dict(ts=ts,node='app',level='INFO',msg='Settlement totals are provisional until the month-end close finishes'))])+'\n'); a=court.investigate(p); print('note dated',ts,'alert day',al['day'],a['verdict'],a['root'])
f=Path('/root/w/dw/0008_classes')
with Bundle(f) as b:
    day=b.alert['day']; T=b.jobs[final_job(b)]['inputs'][0]; print('self view:',rebuild(b,day,None,{T:f'SELECT * FROM "{T}"'}))
for v in ([Decimal('1.5'),float('nan')],[Decimal('1.5'),2.0],[1.0,float('inf')]):
    try: print(v,day_total(['d','x'],[(day,x) for x in v],day))
    except Exception as e: print(v,type(e).__name__)
with Bundle(q) as b:
    c=Case(b); observe.find_reference(c); t=time.time(); observe.ledger_in_doubt(c); print('ledger check',round(time.time()-t,3),'s')
# timestamps with another zone or format
from secant_court.words import norm_ts
print(norm_ts('2026-12-22T01:00:00+05:30'),norm_ts('2026-12-21 03:00:00Z'))
# counts wrongly refused
from secant_court.bundle import not_addable
print({c:not_addable(c) for c in ('orders_per_day','share_count','fee_rate_total','average_order_count')})
