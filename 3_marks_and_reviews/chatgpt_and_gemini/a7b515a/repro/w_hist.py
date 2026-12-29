"""cancel_most and cancel_selfgap again, with ten earlier days in the table in place of three."""
import sys,json,shutil,collections; sys.path.insert(0,sys.argv[1]); from pathlib import Path; from secant_court import court; import duckdb
from datetime import date,timedelta
T=collections.Counter(); O=Path('/root/w/o7/hist_'+Path(sys.argv[1]).name); shutil.rmtree(O,ignore_errors=True); O.mkdir()
for q in sorted(Path('/root/w/o7/push').iterdir()):
    tag=q.name.split('__')[1]
    if tag not in ('calm','cancel_most','cancel_selfgap','rare_part'): continue
    p=O/q.name; shutil.copytree(q,p); day=json.loads((p/'alert.json').read_text())['day']; c=duckdb.connect(str(p/'snapshot.duckdb')); 
    raw=json.loads((sorted(Path('/root/w/o7/push').glob(q.name.split('__')[0]+'__cancel_most'))[0]/'expected.json').read_text())['cause'][6:]
    cols=c.execute(f'describe "{raw}"').fetchall(); dc=[(n,t) for n,t,*_ in cols if t in('DATE',) or 'TIMESTAMP' in t or t=='VARCHAR' and str(c.execute(f'select max("{n}") from "{raw}"').fetchone()[0])[:10]==day]
    n,t=dc[0]; past=[r[0] for r in c.execute(f'select distinct cast(cast("{n}" as varchar) as varchar)[:10] d from "{raw}" order by 1').fetchall() if r[0]<day]; first=past[0]
    amt=[x for x,ty,*_ in cols if ty in('DOUBLE','FLOAT') or ty.startswith('DECIMAL')]
    for i in range(1,8):
        d=(date.fromisoformat(first)-timedelta(days=i)).isoformat(); src=past[i%len(past)] if tag!='cancel_selfgap' else past[-1]
        sel=', '.join(f"cast(replace(cast(\"{x}\" as varchar),'{src}','{d}') as {ty})" if x==n else f'"{x}"*{1+0.01*i}' if x in amt else f'"{x}"' for x,ty,*_ in cols)
        c.execute(f'insert into "{raw}" select {sel} from "{raw}" where cast("{n}" as varchar)[:10]=\'{src}\'')
    c.close(); a=court.investigate(p); T[tag,'closed as fine' if a['verdict']=='FALSE_ALARM' else a['verdict'],(a['root'] or '-').split(':')[0],a['band']]+=1
    if T.total()<6: print(q.name,str(a['why'])[:330])
for x,k in sorted(T.items()): print('T',k,x)
