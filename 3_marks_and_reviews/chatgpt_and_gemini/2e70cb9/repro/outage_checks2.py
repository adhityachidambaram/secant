from outage_checks import *
B,F,L,W=bases; N='round4/base/s36010_nothing'
print('--- N2: level SEVERE')
def severe(d,t):
    for x in d['logs']:
        if x['service']==t['node'] and x['level']=='ERROR': x['level']='SEVERE'
g=[('g',None,'Parse the currency field as a float',-300)]
run('guilty, ERROR',B,g); run('guilty, SEVERE',B,g,edit=severe)
print('--- S1/R1: evidence files whose names look like answers')
def ren(new):
    def f(p,t): (p/'logs.jsonl').rename(p/new)
    return f
import subprocess
from ingest.anything.sources import _ANSWER
for n in ('labels.csv','answers.json','solution.yaml','expected.json','truth_metrics.json','solution_config.yaml','service_truth.json','jwt_public.key','server.key.txt','labels.prod.json','labels.txt'):
    print('   ',n,'skipped' if _ANSWER.search(n) else 'read')
def lab(p,t):
    (p/'labels.json').write_text((p/'changes.json').read_text()); (p/'changes.json').unlink()
run('changes in changes.json',B,g); run('same list in labels.json',B,g,extra=lab)
print('--- G2/N5: monitoring change on a healthy system (alert: ErrorsOrSlowness, requests are failing or slow)')
for s,t2 in (('Observability update','alert thresholds'),('Lower the alert threshold for request errors to 0.1 percent','alertmanager'),
          ('Change the documentation of the request error alert threshold','docs'),('Add a new dashboard panel for the request error limit','grafana'),('Rename the request alert rule file and set its owner','alertmanager')):
    a=run('monitor',N,[('m',t2,s,-1200)]); print('     ',s,'|',a['root'])
print('--- N3: a separate, uninstrumented service whose name extends a healthy one')
for base in (B,F,'round4/base/s36006_memory_leak','round4/base/s36005_crashes'):
  for suf in ('worker','history'):
    def ext(d,t,suf=suf):
        n=t['node']; o=[x for x in t['system']['names'][1:] if x!=n and not any(c[0]==n for c in t['system']['calls'].get(x,[]))][0]; new=f'{o}-{suf}'
        ren1=lambda k: k if not k.startswith(n+'_') else new+k[len(n):]
        d['rows']=[{ren1(k):v for k,v in r.items()} for r in d['rows']]
        for x in d['logs']:
            if x['service']==n: x['service']=new
        d['spans']=[s for s in d['spans'] if s['service']!=n]
        print('   faulty service is now',new,'(no traces);',o,'is healthy')
    run('pod-like name',base,None,edit=ext)
