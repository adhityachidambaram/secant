from outage_checks import *
import collections
def ext(make):
    def f(d,t):
        n=t['node']; o=[x for x in t['system']['names'][1:] if x!=n and not any(c[0]==n for c in t['system']['calls'].get(x,[]))][0]; new=make(o)
        ren1=lambda k: k if not k.startswith(n+'_') else new+k[len(n):]
        d['rows']=[{ren1(k):v for k,v in r.items()} for r in d['rows']]
        for x in d['logs']:
            if x['service']==n: x['service']=new
        d['spans']=[s for s in d['spans'] if s['service']!=n]
        f.new=new; f.o=o
    return f
import glob
tot=collections.Counter()
for base in sorted(glob.glob(str(K/'round4/base/*'))+glob.glob(str(K/'round3b/base/*'))):
    base=str(Path(base).relative_to(K)); t=mc.load(K/base)['truth']
    if not t['node']: continue
    for lab,mk in (('merged (X-worker)',lambda o:o+'-worker'),('control (Xworker)',lambda o:o+'worker')):
        f=ext(mk); a=run(lab,base,None,edit=f)
        r=(a['root'] or '').split(':')[-1]; askers=mc.askers(t,t['node'])
        k='right' if r==f.new else 'healthy namesake blamed' if r==f.o else 'a caller blamed' if r in askers else 'none' if not r or a['verdict']=='INSUFFICIENT_EVIDENCE' else 'other blamed'
        tot[(lab,k,a['band'] if r else '')]+=1
for k,v in sorted(tot.items()): print(v,k)
