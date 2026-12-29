import sys,json,shutil; from pathlib import Path
sys.path.insert(0,'/root/w/repo')
import duckdb
from secant_court import court,trial
from secant_court.bundle import Bundle
from secant_court.replay import final_job, run_sql, rebuild
if sys.argv[1]=='rule':
    for p in sorted(Path('/root/w/dw2_late').glob('*_1.03')):
        k=json.loads((Path('/root/w/dw')/(p.name[:-5]+'.key.json')).read_text())
        for on in (True,False):
            trial.TIME_WHEN_CHANGED=on; a=court.investigate(p); print(p.name,'rule',on,a['verdict'],a['root'],a['band'],'right' if a['root']==k['cause'] else 'WRONG')
if sys.argv[1]=='rowsonly':
    for p in sorted(Path('/root/w/dw2_late').glob('*_1.03')):
        k=json.loads((Path('/root/w/dw')/(p.name[:-5]+'.key.json')).read_text()); q=Path('/root/w/dw2_rows')/p.name; shutil.rmtree(q,ignore_errors=True); shutil.copytree(p,q)
        shutil.copy(Path('/root/w/dw')/p.name[:-5]/'changes.json',q/'changes.json'); a=court.investigate(q); print('rows changed, time right',p.name,a['verdict'],a['root'],a['band'],'right' if a['root']==k['cause'] else 'WRONG')
if sys.argv[1]=='chain':
    f=Path('/root/w/dw/0008_classes'); p=Path('/root/w/chain'); 
    for word in ('current_user','user'):
      for ins in (True,False):
        shutil.rmtree(p,ignore_errors=True); shutil.copytree(f,p)
        jobs=json.loads((p/'jobs.json').read_text()); sql=json.loads((p/'sql.json').read_text())
        with Bundle(f) as b: last=final_job(b); day=b.alert['day']; T=next(t for t in b.jobs[last]['inputs'] if t in sql[last]); num=next(n for n,t in b.columns(T) if t in('DOUBLE',) or t.startswith('DECIMAL'))
        c=duckdb.connect(str(p/'snapshot.duckdb')); c.execute(f'create table mid_t as select * from "{T}"'); c.close()
        jobs['mid']=dict(jobs[last],inputs=[T] if ins else [],outputs=['mid_t']); jobs[last]=dict(jobs[last],inputs=['mid_t' if x==T else x for x in jobs[last]['inputs']])
        sql['mid']=f"SELECT * FROM {T} WHERE {word} = 'svc_billing'"; sql[last]=sql[last].replace(T,'mid_t')
        (p/'jobs.json').write_text(json.dumps(jobs)); (p/'sql.json').write_text(json.dumps(sql))
        with Bundle(p) as b:
            print(word,'step lists its input:',ins,'| rebuild as is',rebuild(b,day),'| input doubled',rebuild(b,day,None,{T:f'SELECT * REPLACE ("{num}"*2 AS "{num}") FROM snap.main."{T}"'}))
