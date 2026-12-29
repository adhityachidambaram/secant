"""Design exam, F3: the true cause isn't among the listed ones (or there are four), and the listed changes are innocent. How often does a chance fit convict them?
Exact undos that add up. The gap is 3 to 20% of the total; every innocent change moves it by 1 to 20%, either way. Convicted: belief 0.9 or more and the repair counts as restored."""
import sys,random; from x_worlds import world,add,repair
R=random.Random(4); N=int(sys.argv[2])
for spread,h in ((0.0,0),(0.0,10),(0.005,10)):
    for n in (1,2,3,4,6,8,10):
        got={'none':0,1:0,2:0,3:0}; amb=0
        for _ in range(N):
            gap=R.uniform(.03,.2)*1000*R.choice((-1,1)); e={f'i{k}':R.uniform(.01,.2)*1000*R.choice((-1,1)) for k in range(n)}
            c,w=world(list(e),add(e)(1000.-gap),1000.,history=h,spread=spread); s=repair._summary(c,w)
            conv=[k for k,v in s.support.items() if v>=.9 and k in s.members]
            if s.status=='restored' and conv: got[len(s.members)]+=1
            elif s.status=='ambiguous': amb+=1
        t=sum(v for k,v in got.items() if k!='none'); print(f"noise {'assumed' if not h else spread}: {n} innocent changes: innocent convicted in {t} of {N} ({100*t/N:.0f}%), by size of the set {[got[i] for i in (1,2,3)]}, left ambiguous {amb}",flush=True)
