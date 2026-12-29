import sys; sys.path.insert(0,'/root/lab'); sys.path.insert(0,'/tmp')
import h
from h import *
if __name__=='__main__':
    J=[('B',k,s) for s in (15,16,17) for k in B if 'harmless' in k]
    with ProcessPoolExecutor(4) as ex:
        for x in ex.map(go,J): print(x[0] if len(x)==3 else x)
