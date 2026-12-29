import sys,os,json,tempfile
from pathlib import Path
code,places=sys.argv[1:3]; os.environ["SECANT_PLACES"]=places
sys.path[:0]=[code,code+"/SECANT_RESEARCH/ingestion"]
import formats
from ingest.anything.assemble import read_any
from secant_court import court
from collections import Counter
r=Path.home()/'data/final2/real'
for n in ['petshop_lowtraffic_test1','petshop_lowtraffic_train3','petshop_hightraffic_test2','petshop_temporaltraffic1_test1']:
    f=r/n
    if not f.exists(): print('no',n); continue
    with tempfile.TemporaryDirectory() as t:
        made=formats.write_all(f,Path(t)/'m')['otlp']
        a=court.investigate(read_any(made,Path(t)/'e'))
        print(n,json.loads((f/'truth.json').read_text())['node'],'|',a.get('verdict'),a.get('root'),list(a.get('suspects') or {})[:12])
        files=[p for p in Path(t,'e').rglob('*') if p.is_file()] 
        if n.endswith('test1') and 'low' in n:
            txt=' '.join(p.read_text(errors='replace') for p in files)
            import re; print(sorted(set(re.findall(r'[\w.\-:]*AWS::[\w:\-]*',txt)))[:40])
