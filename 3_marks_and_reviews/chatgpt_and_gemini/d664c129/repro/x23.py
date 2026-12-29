"""X2: alerts in Secant's own form with fields missing, with JSON files or CSV files beside them. X3: headline against verdict in every folder. python x23.py REPO"""
import sys,os,json,shutil,subprocess
R=sys.argv[1]; B='/tmp/x23_'+os.path.basename(R); shutil.rmtree(B,ignore_errors=True); os.makedirs(B)
src='/tmp/x1_wp10'  # a folder in Secant's own form with a data copy, a day loaded several times
full=json.load(open(src+'/alert.json'))
def one(p):
    x=subprocess.run(['/root/w/venv/bin/python','/root/w/enemy/one.py',R,p],capture_output=True,text=True,cwd=R); l=[y for y in x.stdout.split('\n') if y.startswith('@@')]
    return json.loads(l[-1][2:]) if l else dict(status='crash',err=x.stderr[-200:])
def show(n,j): 
    u=(j.get('src') or {}); print(f"{n:34s} {j['status']:8s} {j.get('verdict')} {j.get('band')} fine={j.get('falsealarm')} | {(j.get('summary') or j.get('err') or '')[:95]!r} | {u.get('understood')} {str(u.get('not_used') or '')[:120]}")
for miss in((),('kind',),('id',),('id','kind'),('summary',),('kind','summary','observed')):
    p=f"{B}/own_{'_'.join(miss) or 'full'}"; shutil.copytree(src,p); json.dump({k:v for k,v in full.items() if k not in miss},open(p+'/alert.json','w')); show('own form, no '+(','.join(miss) or '-'),one(p))
for n in('calm','R1_one_row','R2_replayed_new_ids','K1_9days'):
    p=f'{B}/csv_{n}'; shutil.copytree('/root/w/t10/'+n,p); a=json.load(open(p+'/incident.json')); os.remove(p+'/incident.json'); show('CSV + incident.json '+n,one('/root/w/t10/'+n))
    json.dump(a,open(p+'/alert.json','w')); show('CSV + own-form alert.json '+n,one(p))
    a.pop('kind'); json.dump(a,open(p+'/alert.json','w')); show('  same, no kind',one(p))
