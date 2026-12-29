import sys,json,shutil,collections
from pathlib import Path
import os; sys.path.insert(0,os.environ.get('CODE','/root/w/repo4'))
import duckdb
from datetime import datetime,timedelta
from secant_court import court
from secant_court.bundle import Bundle
from secant_court.replay import final_job
DW=Path('/root/w/dw'); OUT=Path('/root/w/o4/vl_'+sys.argv[1]+os.environ.get('TAG','')); shutil.rmtree(OUT,ignore_errors=True); OUT.mkdir()
nv=lambda s: datetime.fromisoformat(s).replace(tzinfo=None); T=collections.Counter()
for key in sorted(DW.glob('*_classes.key.json')):
    k=json.loads(key.read_text()); f=DW/key.name[:-9]; cause=k['cause']
    if not cause.startswith('change:'): continue
    al=json.loads((f/'alert.json').read_text()); raw=json.loads((f/'changes.json').read_text()); L=raw if isinstance(raw,list) else raw['changes']
    ch=next((c for c in L if 'change:'+c['id']==cause),None)
    if not ch or not ch.get('before') or al['kind']!='value_mismatch': continue
    with Bundle(f) as b:
        runs=[r for r in b.runs if r['job']==ch['target'] and r['day']==al['day'] and r.get('start') and r['start']<=al['fired_at']]
        if not runs or ch['target'] not in b.sql: continue
        r=nv(max(x['start'] for x in runs)); inputs=b.jobs[ch['target']]['inputs']; others=[j for j in b.sql if j!=ch['target']]; last=final_job(b); lastsql=b.sql[last]
    mid=(r+(nv(al['fired_at'])-r)/2).isoformat(timespec='seconds')
    def grow(p,how):
        c=duckdb.connect(str(p/'snapshot.duckdb'))
        for t in inputs:
            cols=c.execute("select column_name,data_type from information_schema.columns where table_name=?",[t]).fetchall()
            days=[x for x,ty in cols if ty=='DATE' or 'TIMESTAMP' in ty or ty=='VARCHAR' and str((c.execute(f'select max("{x}") from "{t}"').fetchone() or [''])[0])[:10]==al['day']]
            nums=[x for x,ty in cols if ty in('DOUBLE','FLOAT') or ty.startswith('DECIMAL')]
            if not days: continue
            w=f" where cast(\"{days[0]}\" as varchar) like '{al['day']}%'"
            if how=='more rows': c.execute(f'insert into "{t}" select * from "{t}"{w} limit (select count(*)/20 from "{t}"{w})'.replace('limit (select count(*)/20','limit (select cast(count(*)/20 as bigint)'))
            elif nums: c.execute(f'update "{t}" set '+', '.join(f'"{x}"="{x}"*{how}' for x in nums)+w)
        c.close()
    def go(tag,M,how):
        p=OUT/f'{f.name}_{tag}_{how}'.replace(' ','_'); shutil.copytree(f,p); (p/'changes.json').write_text(json.dumps(M if isinstance(raw,list) else {**raw,'changes':M}))
        if how: grow(p,how)
        a=court.investigate(p); res='right' if a['root']==cause else 'closed' if a['verdict']=='FALSE_ALARM' else 'none' if not a['root'] else 'WRONG'
        T[tag,str(how),res,a['band']]+=1; print(tag,how,f.name,a['verdict'],a['root'],a['band'],res,'| cause status',((a.get('suspects') or {}).get(cause) or {}).get('verdict'),flush=True)
    M=[dict(c,at=mid) if c is ch else c for c in L]
    if sys.argv[1]=='a':
        for how in (0.97,1.10,'more rows'): go('guilty logged late',M,how)
    if sys.argv[1]=='b':  # innocent edit really made after the run, the guilty one at its true time
        inn=dict(ch,id='late-1',summary='Rename output alias and tidy whitespace',before=ch['after'],after=ch['after']+'\n-- tidy',at=mid)
        sql=json.loads((f/'sql.json').read_text())
        for how in (None,1.03): go('innocent edit after the run',[*L,inn],how)
        # an innocent real edit to the last job after the run
        if last!=ch['target']:
            i2=dict(ch,id='late-2',target=last,summary='Lower the filter on small amounts',before=lastsql,after=lastsql.rstrip(';')+' ',at=mid)
            go('late edit to the last job',[*L,i2],1.03)
for x,n in sorted(T.items(),key=str): print(n,x)
