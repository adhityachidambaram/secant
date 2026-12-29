"""A real fault (the report counts too much) on a day when true business was low, so that the wrong report looks usual."""
import sys,json,shutil,os,statistics
from pathlib import Path
R='/root/w/repo'; sys.path[:0]=[os.environ.get('CODE',R)]
import duckdb
from secant_court import court, observe
from secant_court.bundle import Bundle
from secant_court.replay import final_job, run_sql
DW=Path('/root/w/dw'); OUT=Path('/root/w/quiet'); shutil.rmtree(OUT,ignore_errors=True); OUT.mkdir()
def judge(p):
    a=court.investigate(p); return a['verdict'],a['root'],a['band'],a.get('severity')
import collections; T=collections.Counter()
for key in sorted(DW.glob('*.key.json')):
    k=json.loads(key.read_text()); f=DW/key.name[:-9]
    if k.get('class') not in ('data_quality','code_defect'): continue
    al=json.loads((f/'alert.json').read_text()); day=al['day']
    with Bundle(f) as b:
        last=final_job(b); past=sorted({r['day'] for r in b.runs if r['day']<day})[-14:]
        hist={d:v for d in past if (v:=run_sql(b,b.sql[last],d)[0]) is not None}
    if len(hist)<3: print(f.name,'thin history'); continue
    s=1.004*statistics.median(hist.values())/al['observed']
    p=OUT/f.name; shutil.copytree(f,p)
    c=duckdb.connect(str(p/'snapshot.duckdb'))
    for (t,) in c.execute("select table_name from information_schema.tables where table_type='BASE TABLE'").fetchall():
        cols=c.execute("select column_name,data_type from information_schema.columns where table_name=?",[t]).fetchall()
        days=[n for n,ty in cols if ty in('DATE',) or 'TIMESTAMP' in ty or (ty=='VARCHAR' and str((c.execute(f'select max("{n}") from "{t}"').fetchone() or [''])[0])[:10]==day)]
        nums=[n for n,ty in cols if ty in('DOUBLE','FLOAT') or ty.startswith('DECIMAL')]
        if days and nums:
            c.execute(f'update "{t}" set '+', '.join(f'"{n}"="{n}"*{s}' for n in nums)+f' where cast("{days[0]}" as varchar) like \'{day}%\'')
    c.close()
    al2=dict(al,observed=round(al['observed']*s,2),expected=round(al['expected']*s,2)); (p/'alert.json').write_text(json.dumps(al2))
    ledger={d:round(v,2) for d,v in hist.items()}; ledger[day]=al2['expected']
    for tag,led,note in (('ledger history',ledger,None),('note, other subject',{day:al2['expected']},'settlement service: 3 pending retries for card batch 18, all delivered')):
        (p/'ledger.json').write_text(json.dumps(led))
        logs=(f/'logs.jsonl').read_text()
        if note: logs+=json.dumps(dict(ts=f'{day}T05:00:00',node='card_gateway',level='INFO',msg=note))+'\n'
        (p/'logs.jsonl').write_text(logs)
        res={}
        for on in (True,False):
            observe.LEDGER_DOUBT=on; res[on]=judge(p)
        ok={o:('right' if r[1]==k['cause'] else 'closed as no incident' if r[0]=='FALSE_ALARM' else 'other') for o,r in res.items()}
        T[(tag,'rule on',ok[True])]+=1; T[(tag,'rule off',ok[False])]+=1
        print(f.name,k['class'],tag,'| usual',round(statistics.median(hist.values())),'report',al2['observed'],'true',al2['expected'],'| ON',res[True][:3],'| OFF',res[False][:3],'cause',k['cause'])
for x,n in sorted(T.items()): print(n,x)
