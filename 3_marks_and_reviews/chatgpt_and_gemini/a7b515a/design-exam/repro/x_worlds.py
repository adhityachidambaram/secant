"""Design exam, part A: the court's maths (repair.Worlds) with replays replaced by a known function of what is taken out. Usage: x_worlds.py <repo>"""
import sys,random,time,tracemalloc,itertools,math; sys.path.insert(0,sys.argv[1])
from types import SimpleNamespace as NS
from secant_court import repair
from secant_court.case import Effect
F=[None]
repair.without=lambda b,undos,day:(F[0](frozenset(u['k'] for u in undos)),None)
def world(keys,total,expected,noise=0.0,trials=0,history=0,spread=0.0,ledger=True):
    F[0]=total
    c=NS(options={k:[Effect('undoing it',drafts=(({'k':k},),),noise=noise,trials=trials)] for k in keys},b=NS(contract={}),day='d',now=total(frozenset()),expected=expected,
         has_ledger=ledger,usual_spread=spread,history_days=history,alert=dict(kind='value_mismatch',observed=1),allowed=.005,known_wrong=ledger,disable=(),rebuilds_right=False,truth='ledger',suspects={},undo_of={},same_damage={})
    w=repair.Worlds(c); return c,w
def show(tag,c,w):
    s=repair._summary(c,w); print(f"{tag:58s} {s.status:9s} best={list(dict(w.best))} belief={ {k:round(v,2) for k,v in s.support.items()} } value={s.value} loud={len(w.loud)}")
    return s
add=lambda e:(lambda base:(lambda out: base+sum(e[k] for k in out)))
if __name__=='__main__':
    print('--- F1: four faults, three at most')
    for name,e in (('4 equal parts',dict(A=25,B=25,C=25,D=25)),('40 30 25 5',dict(A=40,B=30,C=25,D=5)),('50 30 19 1',dict(A=50,B=30,C=19,D=1)),('five parts',dict(A=30,B=25,C=20,D=15,E=10))):
        c,w=world(list(e),add(e)(900.),900.+sum(e.values())); show('F1 '+name,c,w)
    e=dict(A=25,B=25,C=25,D=25,X=50); c,w=world(list(e),add(e)(900.),1000.); show('F1 4 faults of 25 and an innocent change of 50',c,w)
    e=dict(A=20,B=30,C=15,D=35,X=100.4); c,w=world(list(e),add(e)(900.),1000.); show('F1 4 faults, one innocent change of 100.4',c,w)
    print('--- F2/F4: faults that act together')
    c,w=world(['A','B'],lambda o:1000. if o>={'A','B'} else 900.,1000.); show('each alone moves nothing, both restore',c,w)
    c,w=world(['A','B'],lambda o:1000. if o>={'A','B'} else 900.+(12 if 'A' in o else 0)+(12 if 'B' in o else 0),1000.); show('each alone 1.2%, both restore',c,w)
    for n in (5,6,8,12):
        inn=[f'i{k}' for k in range(n-2)]; mv={k:(-1)**j*(15+3*j) for j,k in enumerate(inn)}
        c,w=world(['A','B',*inn],lambda o:(1000. if o>={'A','B'} else 900.+(12 if 'A' in o else 0)+(12 if 'B' in o else 0))+sum(mv[k] for k in o if k in mv),1000.); show(f'the same among {n-2} innocent changes',c,w)
    print('--- MC-01, MC-02, F3: single numbers')
    print('fit(0.05,0.001)=',repair.fit(.05,.001),' fit(0,0.0025)=',round(repair.fit(0,.0025),2))
    c,w=world(['A'],lambda o:990. if o else 900.,1000.); show('ledger itself 1% off, no healthy days',c,w)
    c,w=world(['A'],lambda o:960. if o else 900.,1000.); show('undo leaves 4% unexplained',c,w)
    print('--- F7/FM-01: how many combinations')
    for n in (10,15,30,60,100,150,220):
        e={f'k{i}':(-1)**i*(15+i%40) for i in range(n)}; t=time.time(); tracemalloc.start(); calls=[0]; f=add(e)(900.)
        def g(o): calls[0]+=1; return f(o)
        c,w=world(list(e),g,1000.); peak=tracemalloc.get_traced_memory()[1]/1e6; tracemalloc.stop()
        print(f'  {n} loud: {len(w.belief):>9,} combinations, {calls[0]} replays, {time.time()-t:.1f} s, {peak:.0f} MB, best {len(w.best)} members, exactly replayed: {w.best in w.seen}',flush=True)
