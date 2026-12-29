import sys,tempfile,json; code=sys.argv[1]; sys.path[:0]=[code]
from ingest.anything import read_any
from secant_court.court import investigate
for f in sys.argv[2:]:
    o=tempfile.mkdtemp()+'/o'; read_any(f,o); src=json.load(open(o+'/source.json')); L=json.load(open(o+'/ledger.json')); p=investigate(o)
    print(f,p['verdict'],p['band'],p['root'],(p.get('reference') or {}).get('kind'),(p.get('reference') or {}).get('value'),'| ledger',list(L.items())[-1:],'\n   assumed',[a for a in src['assumed'] if 'eference' in a or 'added up' in a],'\n   missing',[a for a in src['not_available'] if 'eference' in a], '\n   why',str(p.get('why'))[:200],p['missing_evidence'][:2])
