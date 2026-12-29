import sys,json,subprocess,collections; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
E=Path('/mnt/project-files/secant-reviews/enemy-cases'); code,sub=sys.argv[1:3]; A=json.load(open(E/'answers.json'))
src=open(E/'score.py').read().replace("H=set(json.load(open('held.json')))","H=set()").replace("open('answers.json')",f"open('{E}/answers.json')"); ns={'__name__':'x'}; exec(src,ns)
def run(c):
    r=subprocess.run([sys.executable,str(E/'one.py'),code,str(E/sub/c)],capture_output=True,text=True,timeout=120); l=[x for x in r.stdout.splitlines() if x.startswith('@@')]
    return c,json.loads(l[-1][2:]) if l else dict(status='crash',err=r.stderr[-300:])
cs=sorted(x.name for x in (E/sub).iterdir() if x.name in A)
with ThreadPoolExecutor(4) as ex: R=dict(ex.map(run,cs))
g={c:ns['grade'](c,o) for c,o in R.items()}; print(sub,len(cs),collections.Counter(g.values()))
if len(sys.argv)>3:
    for c in cs: o=R[c]; print(c,A[c]['verdict'][:6],A[c]['cause'][:2],'|',g[c],'|',o.get('verdict'),o.get('root'),o.get('band'),o.get('err','')[:140].replace('\n',' '))
