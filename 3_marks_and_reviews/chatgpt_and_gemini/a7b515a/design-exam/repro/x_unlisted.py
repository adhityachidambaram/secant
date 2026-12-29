"""Whole runs, F3: the record of the guilty change is removed from the evidence. Is an innocent recorded change named, and how sure? Usage: x_unlisted.py <repo> <seed> <n> <out>"""
import sys,json,collections; sys.path.insert(0,sys.argv[1])
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
def one(a):
    from secant_court import court
    p,key=a; f=p/'changes.json'
    if not f.exists(): return None
    ch=json.loads(f.read_text()); rows=ch if isinstance(ch,list) else ch.get('changes',ch); guilty=[x for x in (key.get('cause'),key.get('also')) if x and x.startswith('change:')]
    if not guilty: return None
    ids=lambda c:f"change:{c.get('id') or c.get('change_id')}"
    r=[]
    for cut in (False,True):
        if cut:
            left=[c for c in rows if ids(c) not in guilty]
            if len(left)==len(rows) or not left: return None
            f.write_text(json.dumps(left if isinstance(ch,list) else {**ch,'changes':left}))
        try: k=court.investigate(p)
        except Exception as e: r.append(('crash',type(e).__name__+str(e)[:80])); continue
        root=k.get('root') or 'nothing'; r.append(('guilty' if root in guilty else 'INNOCENT CHANGE' if root.startswith('change:') else root.split(':')[0],k['band'],k['confidence']))
    return key.get('class') or p.name,p.name,r
if __name__=='__main__':
    from bench import suite
    out=Path(sys.argv[4]); rows=suite.build(out,int(sys.argv[2]),['classes','legitimate_changes','one_kind_of_row','two_faults'],int(sys.argv[3]))
    with ProcessPoolExecutor(4) as pool: res=[x for x in pool.map(one,[(out/r['id'],r['key']) for r in rows]) if x]
    a,b=collections.Counter(),collections.Counter()
    for c,n,r in res:
        a[r[0][:2]]+=1; b[r[1][:2]]+=1
        if r[1][0]=='INNOCENT CHANGE' and r[1][1]!='LOW': print('  ',n,c,r)
    print(len(res),'incidents\n as built',dict(a),'\n guilty record removed',dict(b))
