"""Secant's own recorded systems in the repository: right answers before and after. python sysreg.py <code>"""
import sys,json,tempfile; from pathlib import Path; from collections import Counter; from concurrent.futures import ProcessPoolExecutor
ROOT=Path(sys.argv[1]); sys.path[:0]=[str(ROOT),str(ROOT/'SECANT_RESEARCH/ingestion')]
def one(a):
    f,form=a; import formats; from ingest.anything import read_any; from secant_court import court
    t=json.loads((f/'truth.json').read_text()); d=Path(tempfile.mkdtemp())
    try:
        made=formats.write_all(f,d/'m')[form]; p=court.investigate(read_any(made,d/'e'))
    except Exception as e: return f.name,form,t.get('node'),f'error {type(e).__name__}',None
    return f.name,form,t.get('node'),(p['root'] or '').partition(':')[2],p['band']
if __name__=='__main__':
    from tests.test_quiet_faults import SYSTEMS
    fs=[f for f in sorted(SYSTEMS.iterdir()) if (f/'truth.json').exists()]; import formats
    forms=['otlp']; print(len(fs),forms)
    with ProcessPoolExecutor(4) as ex: got=list(ex.map(one,[(f,x) for f in fs for x in forms]))
    json.dump(got,open(sys.argv[2],'w'))
    for x in forms: g=[r for r in got if r[1]==x]; print(x,sum((r[3]==(r[2] or '')) for r in g),'of',len(g),'sure wrong',sum(r[3]!=(r[2] or '') and r[4] not in ('LOW',None) for r in g),'errors',sum(str(r[3]).startswith('error') for r in g))
