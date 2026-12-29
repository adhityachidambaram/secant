import re,sys; sys.path.insert(0,'/root/work/r10/code'); src=open('/mnt/project-files/secant-training/round2/real2.py').read()
src=src.replace('import data  # noqa: F401  sets the path to the repository\n','').replace('(("latency", "p90"), "latency-90"),','(("latency", "p90"), "latency-90"), (("latency", "p95"), "latency-95"), (("latency", "p99"), "latency-99"), (("latency", "Average"), "latency-average"),')
ns={'__name__':'x','__file__':'/tmp/x.py'}; exec(compile(src,'real2','exec'),ns)
from pathlib import Path; ns['petshop'](Path('/root/work/real/petshop/dataset'),Path('/root/work/real/pet5'))
