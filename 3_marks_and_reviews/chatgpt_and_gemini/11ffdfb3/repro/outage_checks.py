import sys,json,copy,random,shutil,tempfile
from pathlib import Path
R=Path('/root/w/repo9'); K=R/'SECANT_RESEARCH/breaking_kit'
sys.path[:0]=[str(R),str(K)]
import make_cases as mc
from datetime import datetime,timezone
from ingest.anything.assemble import read_any
from secant_court import court
stamp=lambda s: datetime.fromtimestamp(s,timezone.utc).isoformat().replace('+00:00','Z')
import os
OUT=Path(f'/root/w/o9/run_{os.getpid()}'); shutil.rmtree(OUT,ignore_errors=True); OUT.mkdir()
def run(tag,base,changes=None,edit=None,extra=None):
    d=mc.load(K/base); t=d['truth']; f=t['fault_on']
    if edit: d=edit(d,t) or d
    mc.CASES=OUT; name=f"{tag}__{Path(base).name}"
    mc.write(name,d,{},{})
    p=OUT/name; (p/'expected.json').unlink()
    if changes:
        ch=[{**dict(id=i,type='deploy',service=s or t['node'],summary=w,author='platform'),**({'at':stamp(f+dt)} if dt is not None else {})} for i,s,w,dt in changes]
        (p/'changes.json').write_text(json.dumps(dict(changes=ch)))
    if extra: extra(p,t)
    with tempfile.TemporaryDirectory() as tmp:
        ev=read_any(p,Path(tmp)/'e'); a=court.investigate(ev)
    print(f"{tag:26s} {Path(base).name:18s} truth={str(t['node']):9s} -> {a['verdict']:22s} root={a['root']} {a['band']} {a['confidence']}")
    return a
bases=['round4/base/s36002_bug','round4/base/s36003_refuses','round4/base/s36004_lock','round4/base/s36009_wrong_key']
if __name__=='__main__':
    B,F,L,W=bases
    print('--- plain'); [run('plain',b) for b in bases]
    print('--- ChatGPT part1 C1: real cause is a broad upgrade, beside a harmless specific change')
    run('C1',B,[('up',None,'Upgrade Python runtime',-60),('spec',None,'Format the currency as a string in the receipt',-3000)])
    run('C1',F,[('up',None,'Upgrade the web framework',-60),('spec',None,'Raise the limit on requests per page',-3000)])
    run('C1',L,[('up',None,'Migrate to the new runtime',-60),('spec',None,'Add an index to the database',-3000)])
    print('--- ChatGPT part1 C2: the only change came AFTER the trouble (a hotfix)')
    run('C2 +5h',B,[('late',None,'Parse the currency field again',5*3600)])
    run('hotfix +40min',B,[('fix',None,'Fix KeyError when the currency field is missing',2400)])
    run('hotfix +40min',F,[('fix',None,'Raise the rate limit after too many requests',2400)])
    run('hotfix +40min',L,[('fix',None,'Shorten the database lock timeout',2400)])
    run('hotfix +40min',W,[('fix',None,'Restore the key permission for inventory calls',2400)])
    print('--- G1 / Gemini C1: an inert word hides a guilty change')
    for s in ('Upgrade monitoring agent','Change the text column for currency to an integer','Copy currency out of the payload and drop the field','Drop the currency column owner no longer uses','Parse currency from the new test provider'):
        a=run('inert',B,[('g',None,s,-300)]); print('     ',s,'| named' if a['root']=='change:g' else '| not named')
