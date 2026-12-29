import sys,json,shutil,os
from pathlib import Path
sys.path.insert(0,'/root/w/repo')
import duckdb
from datetime import datetime
from secant_court import court
from secant_court.bundle import Bundle
from secant_court.replay import final_job, run_sql
DW=Path('/root/w/dw'); part=sys.argv[1]; OUT=Path('/root/w/dw2_'+part); shutil.rmtree(OUT,ignore_errors=True); OUT.mkdir()
nv=lambda s: datetime.fromisoformat(s).replace(tzinfo=None)
def show(tag,f,p,cause):
    a=court.investigate(p); s=(a.get('suspects') or {}).get(cause) or {}
    print(f"{tag:34s} {f.name} {a['verdict']:22s} root={a['root']} {a['band']} | true cause {cause} is {s.get('verdict')}"); return a
if part=='late':
    # the guilty edit logged after the run (late logging), and the input rows touched since (late rows, +3%)
    n=0
    for key in sorted(DW.glob('*_classes.key.json')):
        k=json.loads(key.read_text()); f=DW/key.name[:-9]; cause=k['cause']
        if not cause.startswith('change:'): continue
        al=json.loads((f/'alert.json').read_text()); raw=json.loads((f/'changes.json').read_text()); L=raw if isinstance(raw,list) else raw['changes']
        ch=next((c for c in L if 'change:'+c['id']==cause),None)
        if not ch or not ch.get('before') or al['kind']!='value_mismatch': continue
        with Bundle(f) as b:
            runs=[r for r in b.runs if r['job']==ch['target'] and r['day']==al['day'] and r.get('start') and r['start']<=al['fired_at']]
            if not runs or ch['target'] not in b.sql: continue
            r=nv(max(x['start'] for x in runs)); at=(r+(nv(al['fired_at'])-r)/2).isoformat(timespec='seconds'); last=final_job(b); inputs=b.jobs[ch['target']]['inputs']
        for grow in (0,1.03):
            p=OUT/f"{f.name}_{grow}"; shutil.copytree(f,p)
            M=[dict(c,at=at) if c is ch else c for c in L]; (p/'changes.json').write_text(json.dumps(M if isinstance(raw,list) else {**raw,'changes':M}))
            if grow:
                c=duckdb.connect(str(p/'snapshot.duckdb'))
                for t in inputs:
                    cols=c.execute("select column_name,data_type from information_schema.columns where table_name=?",[t]).fetchall()
                    days=[x for x,ty in cols if ty=='DATE' or 'TIMESTAMP' in ty or ty=='VARCHAR' and str((c.execute(f'select max("{x}") from "{t}"').fetchone() or [''])[0])[:10]==al['day']]
                    nums=[x for x,ty in cols if ty in('DOUBLE','FLOAT') or ty.startswith('DECIMAL')]
                    if days and nums: c.execute(f'update "{t}" set '+', '.join(f'"{x}"="{x}"*{grow}' for x in nums)+f" where cast(\"{days[0]}\" as varchar) like '{al['day']}%'")
                c.close()
            show('late log'+(', rows grew 3% since' if grow else ''),f,p,cause)
if part=='misc':
    # value_column in another case; alert without kind; log line of the next day
    for i in ('0008','0032'):
        f=next(x for x in DW.glob(i+'_*') if x.is_dir()); k=json.loads(Path(str(f)+'.key.json').read_text()); al=json.loads((f/'alert.json').read_text())
        with Bundle(f) as b: 
            t=b.jobs[final_job(b)]['outputs'][0]; col=b.number_column(t,None); print(t,[n for n,_ in b.columns(t)],al.get('value_column'))
        num=[n for n,_ in b.columns(t)][1] if False else col
        for tag,vc in (('value_column exact',num),('value_column UPPER',num.upper())):
            p=OUT/(f.name+tag[-5:].strip()); shutil.copytree(f,p); (p/'alert.json').write_text(json.dumps(dict(al,value_column=vc))); show(tag+' '+vc,f,p,k['cause'])
    c=duckdb.connect(); 
    for q in ("select user","select session_user","select current_user","select system_user"):
        try: print(q,c.execute(q).fetchall())
        except Exception as e: print(q,type(e).__name__)
if part=='kind':
    sys.path.insert(0,'/root/w/scripts'); import outage_checks as o, tempfile
    from ingest.anything.assemble import read_any
    d=o.mc.load(o.K/o.bases[0]); t=d['truth']; o.mc.CASES=OUT; o.mc.write('k',d,{},{}); p=OUT/'k'; (p/'expected.json').unlink()
    (p/'changes.json').write_text(json.dumps(dict(changes=[dict(id='g',type='deploy',service=t['node'],summary='Parse the currency field as a float',at=o.stamp(t['fault_on']-300))])))
    for am in ('as is','no alert file'):
        if am!='as is': (p/'alertmanager.json').unlink()
        ev=read_any(p,OUT/('e_'+am[:2])); al=json.loads((Path(ev)/'alert.json').read_text()); a=court.investigate(ev); print(am,'alert kind',al.get('kind'),a['verdict'],a['root'],a['band'])
    al.pop('kind'); (Path(ev)/'alert.json').write_text(json.dumps(al))
    try: a=court.investigate(ev); print('hand-made evidence, no kind:',a['verdict'],a['root'],a['band'])
    except Exception as e: print('no kind:',type(e).__name__,e)
