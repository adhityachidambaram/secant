"""S1 (an address as a part's name ends up in the answer), and a log with 2026/12/28 dates."""
import sys,json,shutil,tempfile; sys.path.insert(0,'/root/w/repo6'); from pathlib import Path; from secant_court import court; import duckdb
q=sorted(Path('/root/w/o6/claims').glob('*__cancel'))[0]; a=court.investigate(q); gone=a['why'].split('has no rows for ')[1].split(' today')[0]; tab,col=a['why'].split("don't: ")[1].split(' has')[0].split('.')
for new in ('jane.roe@example.com','customer-secret-4821'):
    p=Path(tempfile.mkdtemp())/q.name; shutil.copytree(q,p); c=duckdb.connect(str(p/'snapshot.duckdb')); c.execute(f'update "{tab}" set "{col}"=? where "{col}"=?',[new,gone]); c.close(); r=court.investigate(p); print(new,'shown as is in the answer:',new in json.dumps(r,default=str))
p=Path(tempfile.mkdtemp())/q.name; shutil.copytree(q,p); L=[json.loads(x) for x in (p/'logs.jsonl').read_text().splitlines() if x.strip()]
for x in L: x['ts']=str(x.get('ts','')).replace('-','/',2).replace('T',' ')
(p/'logs.jsonl').write_text('\n'.join(map(json.dumps,L)))
try: r=court.investigate(p); print('slash dates, native folder:',r['verdict'],r['root'],'(was',a['verdict'],a['root'],')')
except Exception as e: print('slash dates, native folder:',type(e).__name__,e)
from ingest.anything.assemble import read_any
from datetime import datetime,timezone
d=Path(tempfile.mkdtemp()); (d/'in').mkdir(); (d/'in/alert.json').write_text(json.dumps(dict(alerts=[dict(labels=dict(alertname='x',service='shop'),startsAt='2026-12-28T11:30:00Z')])))
(d/'in/shop.log').write_text('\n'.join(f'2026/12/28 11:{m:02d}:34 ERROR shop cannot read field price' for m in range(20,40)))
try: e=read_any(d/'in',d/'out'); r=court.investigate(e); print('slash dates, foreign log:',r['verdict'],r['root'])
except Exception as e: print('slash dates, foreign log:',type(e).__name__,e)
