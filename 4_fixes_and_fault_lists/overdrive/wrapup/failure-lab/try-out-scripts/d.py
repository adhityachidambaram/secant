import sys; sys.path.insert(0,'/root/lab')
from lab.build import *
import sys
for name in sys.argv[1:]:
  for i in range(7):
    r=random.Random(i); s=System(i+50); f=B[name](s,r)
    print(name[:26],[(x.node,round(s.s[x.node].load,2) if x.node in s.s else 0) for x in f],[tuple(round(v,2) for v in edge_hurt(play(s,g,i,1.79e9),s)) for g in ([f[0]],[f[1]],f)], [x.load or x.workers for x in f])
