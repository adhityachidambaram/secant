from datetime import datetime
import random
def add(mult,later):
    def f(d,t):
        f0=t['fault_on']; rnd=random.Random(5)
        tk=next(k for k in d['rows'][0] if k in('time','timestamp','ts'))
        for r in d['rows']:
            s=float(r[tk])
            r['nightlybackup_cpu']=round((0.1 if s<f0+later else 0.1*mult)*rnd.uniform(.95,1.05),4)
    return f
