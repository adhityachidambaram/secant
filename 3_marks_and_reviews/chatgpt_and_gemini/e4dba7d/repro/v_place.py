import ingest.anything.assemble as A
A._Reading._set_aside_unplaced=lambda self,r: r
exec(open('/root/w/scripts4/outage_checks3.py').read().replace('from outage_checks import *','from outage_checks import *\nimport outage_checks; from pathlib import Path\nOUT=outage_checks.OUT=Path("/root/w/o4/run_place"); OUT.mkdir(exist_ok=True)'))
