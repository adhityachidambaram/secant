import sys,time,tempfile,json,resource; sys.path.insert(0,sys.argv[1])
from ingest.anything import read_any
from secant_court.court import investigate
o=tempfile.mkdtemp()+'/o'; t=time.time(); read_any(sys.argv[2],o); a=time.time()-t; p=investigate(o); s=json.load(open(o+'/source.json'))
print(sys.argv[2].split('/')[-1],f"read {a:.1f}s all {time.time()-t:.1f}s {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024}MB",p['verdict'],p['band'],p['root'],'| not read:',[x[:230] for x in s['not_used']][:3])
