"""An innocent container whose processor use goes up 4 times (a nightly job) beside a real outage: does Secant still name the real one?"""
from outage_checks import *
import collections,glob,random,io,contextlib
import secant_court.telemetry as T
def add(mult,later):
    def f(d,t):
        f0=t['fault_on']; rnd=random.Random(5)
        tk=next(k for k in d['rows'][0] if k in('time','timestamp','ts'))
        for r in d['rows']:
            s=float(r[tk])
            r['nightlybackup_cpu']=round((0.1 if s<f0+later else 0.1*mult)*rnd.uniform(.95,1.05),4)
    return f
tot=collections.Counter()
for base in sorted(glob.glob(str(K/'round4/base/*'))+glob.glob(str(K/'round3b/base/*'))):
    base=str(Path(base).relative_to(K)); t=mc.load(K/base)['truth']
    if not t['node']: continue
    for lab,e in (('x4, 6 s before',add(4,-6)),('x4, 3 s before',add(4,-3)),('x4, 3 s later',add(4,3)),('x4, 6 s later',add(4,6)),('x4, 10 s later',add(4,10))):
      for rule in (True,False):
        T.HELD_BACK=rule
        try: a=run(lab,base,None,edit=e)
        except ZeroDivisionError: tot[(lab,"rule on" if rule else "rule off","CRASH","")]+=1; print("CRASH",lab,base,rule); continue
        r=(a['root'] or '').split(':')[-1]
        tot[(lab,'rule on' if rule else 'rule off','right' if r==t['node'] or (a['root'] or '').startswith('change') else 'bystander blamed' if r=='nightlybackup' else 'none' if not r else 'other',a['band'] if r else '')]+=1
for k,v in sorted(tot.items()): print('TOT',v,k)
