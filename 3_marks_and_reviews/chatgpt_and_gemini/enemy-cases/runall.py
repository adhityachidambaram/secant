import subprocess,json,sys; from concurrent.futures import ThreadPoolExecutor; from pathlib import Path
repo,folder,out=sys.argv[1:4]
def r(p):
    try: q=subprocess.run(['/root/w/venv/bin/python','one.py',repo,str(p)],capture_output=True,text=True,timeout=150); l=[x for x in q.stdout.split('\n') if x.startswith('@@')]; o=json.loads(l[-1][2:]) if l else dict(status='crash',err=(q.stderr or q.stdout)[-600:])
    except subprocess.TimeoutExpired: o=dict(status='timeout')
    return p.name,o
ps=sorted(p for p in Path(folder).iterdir() if p.is_dir())
with ThreadPoolExecutor(4) as ex: json.dump(dict(ex.map(r,ps)),open(out,'w'),indent=1)
