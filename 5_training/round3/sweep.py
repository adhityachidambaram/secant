"""Runs a list of trainings, three at a time. python sweep.py file"""
import subprocess,sys
from concurrent.futures import ThreadPoolExecutor
jobs=[l.split() for l in open(sys.argv[1]) if l.strip()]
def go(j): return subprocess.run([sys.executable,'train.py',*j],capture_output=True,text=True)
with ThreadPoolExecutor(int(sys.argv[2]) if len(sys.argv)>2 else 3) as p:
    for j,r in zip(jobs,p.map(go,jobs)): print(r.stdout+r.stderr[-300:],flush=True)
