"""Whole runs on 12 recorded outages: a measure that was always zero on an innocent service; readings that all stop; metrics alone."""
import sys; part='x_e2e'; sys.argv=['x',part]
from v_out import *
def innocent(d,t):
    s=d['truth']['system']; near={t['node'],*[c[0] for c in s['calls'].get(t['node'],[])],*[a for a,cs in s['calls'].items() if any(c[0]==t['node'] for c in cs)]}
    return next((n for n in s['names'] if n not in near),s['names'][0])
def zero(amount,measure):
    def f(d,t):
        n=innocent(d,t); f.n=n
        for r in d['rows']: r[f'{n}_{measure}']='0' if float(r['time'])<t['fault_on'] else str(amount)
    return f
def only_metrics(g=None):
    def f(d,t):
        d['spans'],d['logs']=[],[]
        if g: g(d,t); f.n=g.n
    return f
def silent(d,t):
    for r in d['rows']:
        if float(r['time'])>=t['fault_on']:
            for k in r:
                if k!='time': r[k]=''
def cut(d,t): d['rows']=[r for r in d['rows'] if float(r['time'])<t['fault_on']]; d['spans'],d['logs']=[],[]
if __name__=='__main__':
    d=mc.load(K/B[0][0]); print({k:v for k,v in list(d['rows'][0].items())[:14]})
    C=collections.Counter()
    z=zero(1e-6,'disk'); q=zero(1e-6,'disk')
    for tag,e in (('plain',None),('zero disk 1e-6',z),('metrics only',only_metrics()),('metrics only, zero disk',only_metrics(q)),('readings stop, metrics only',cut)):
        for b,k in B:
            try: a,t=runc(tag,b,[],edit=e)
            except Exception as ex: C[tag,type(ex).__name__+str(ex)[:60]]+=1; continue
            n=getattr(e,'n',None); r=(a['root'] or 'nothing').split(':')[-1]; C[tag,'right' if r==t['node'] else 'INNOCENT WITH ZERO DISK' if r==n else 'other' if r!='nothing' else 'nothing: '+str(a['outcome'] if 'outcome' in a else a['verdict']),a['band']]+=1
    for x,n in sorted(C.items(),key=str): print('T',n,x)
