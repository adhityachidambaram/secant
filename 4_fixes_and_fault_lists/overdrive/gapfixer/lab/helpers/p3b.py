import sys, tempfile; code=sys.argv[1]; sys.path.insert(0,code); sys.path.insert(0,'/root/work/aud')
src=open('/mnt/project-files/secant-overdrive/audit-probes/p3.py').read().replace('/root/w/scripts','/root/work/aud').replace("/root/w/b3/", tempfile.mkdtemp()+'/')
exec(src)
from ingest.anything import read_any; from secant_court.court import investigate; import pathlib,collections
c=collections.Counter()
for p in sorted(pathlib.Path(B).iterdir()):
    r=investigate(read_any(p,tempfile.mkdtemp()+'/o')); c[p.name.split('_x')[0], r['verdict']=='FALSE_ALARM']+=1
print(code, dict(c))
