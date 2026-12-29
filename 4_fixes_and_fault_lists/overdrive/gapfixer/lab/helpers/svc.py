import sys,tempfile,json; sys.path.insert(0,sys.argv[1])
from ingest.anything import read_any
from secant_court.court import investigate
for f in sys.argv[2:]:
    o=tempfile.mkdtemp()+'/o'
    try: read_any(f,o); p=investigate(o); print(f.split('/')[-1],p['verdict'],p['band'],p['root'],'also',p.get('others_plausible'),'|',str(p.get('why'))[:150])
    except Exception as e: print(f,'RAISES',type(e).__name__,str(e)[:100])
