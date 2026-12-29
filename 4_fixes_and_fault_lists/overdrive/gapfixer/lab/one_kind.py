import sys,json,random; import mix,world,score
from concurrent.futures import ProcessPoolExecutor
def go(a):
    code,kind,k,seed=a
    if score.CODE is None: score.use(code)
    from secant_court.court import investigate
    import tempfile
    rng=random.Random(seed*31+k); edits=rng.sample(sorted(world.FAULTS),k); d=tempfile.mkdtemp()
    key=world.make(d+'/c',seed,edits,[],tweak=mix.damage([kind])); p=investigate(d+'/c'); named={s for s in (p['root'],*p['others_confirmed'],*(p.get('causes') or [])) if s}
    want=[{f'change:{g}'} for g in key['guilty']]+[mix.DATA[kind][1]]; found=sum(bool(w&named) for w in want); extra=len([n for n in named if not any(n in w for w in want)]); r=p['repair'] or {}
    return kind,k,seed,found,len(want),extra,p['band'],r.get('status'),r.get('basis'),[x if x[:7]!='change:' else 'e' for x in r.get('members',[])]
if __name__=='__main__':
    with ProcessPoolExecutor(2) as ex:
        for x in ex.map(go,[(sys.argv[1],kd,k,s) for kd in (sys.argv[2].split(',') if len(sys.argv)>2 else mix.DATA) for k in (1,3) for s in (711,712)]): print(*x)
