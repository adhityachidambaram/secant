import sys,json,time,traceback; repo,b=sys.argv[1:3]; sys.path.insert(0,repo)
from pathlib import Path; import tempfile
o=dict(status='ok'); t=time.time()
try:
    from tools.evidence_folder import load_bundle,UnreadableBundle
    from agent.graph import run_secant
    from agent.gate import plan_hash_of
except Exception as e: print(json.dumps(dict(status='import',err=repr(e)))); sys.exit()
try:
    bundle=load_bundle(b); pk,tr,st=run_secant(bundle,level=1); d=json.loads(pk.model_dump_json()); c=d.get('court') or {}
    o.update(verdict=c.get('verdict'),root=c.get('root'),causes=c.get('causes'),band=d['diagnosis']['confidence_band'],falsealarm=d['observe']['is_false_alarm'],summary=d['diagnosis']['root_cause_summary'][:700],keys=sorted(c)[:0],places=c.get('places'),susp={k:[v.get('verdict'),(v.get('summary') or '')[:90]] for k,v in list((c.get('suspects') or {}).items())[:14]},src=c.get('source') or c.get('reading') or d.get('source'),ck=[k for k in c])
except (UnreadableBundle,ValueError) as e: o.update(status='refused',err=f'{type(e).__name__}: {e}'[:600])
except Exception as e: o.update(status='crash',err=traceback.format_exc()[-700:])
o['s']=round(time.time()-t,1); print('@@'+json.dumps(o,default=str))
