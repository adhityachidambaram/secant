"""go.py <bundle> [timeout]: run the public door on one bundle, print a line."""
import sys,json,subprocess,time,tempfile,os,resource
def go(b,limit=60,repo='/root/w/repo',show=True):
    out=tempfile.mkdtemp(); t=time.time()
    try:
        p=subprocess.run(['/root/w/venv/bin/python','/root/w/scripts/timed.py','/root/w/venv/bin/python','-m','agent','--bundle',os.path.abspath(str(b)),'--out',out],cwd=repo,capture_output=True,text=True,timeout=limit,start_new_session=True)
    except subprocess.TimeoutExpired:
        subprocess.run(["pkill","-f",f"agent --bundle {os.path.abspath(str(b))} "]); return dict(ended=f'STILL RUNNING after {limit}s')
    s=round(time.time()-t,1); err=p.stderr.strip().splitlines(); mb=int(err[-1])//1024 if err and err[-1].isdigit() else None
    f=os.path.join(out,'approval_package.json')
    if not os.path.exists(f):
        c=[x for x in os.listdir(out)]
        return dict(ended=f'exit {p.returncode}',s=s,mb=mb,last=[x[:160] for x in err[-3:-1]],files=c)
    k=json.load(open(f)); c=k.get('court') or {}
    return dict(ended=p.returncode,s=s,mb=mb,verdict=c.get('verdict'),root=c.get('root'),band=c.get('band'),conf=c.get('confidence'),why=str(c.get('why') or k['diagnosis']['root_cause_summary'])[:200],plausible=c.get('others_plausible'),reading=c.get('reading'),error=c.get('error'),ref=c.get('reference'))
if __name__=='__main__':
    import concurrent.futures as cf
    lim=int(os.environ.get('LIMIT','60'))
    with cf.ThreadPoolExecutor(int(os.environ.get('P','3'))) as ex:
        for b,r in zip(sys.argv[1:],ex.map(lambda b:go(b,lim),sys.argv[1:])):
            rd=r.pop('reading',None) or {}
            print('##',os.path.basename(b.rstrip('/')),json.dumps({k:v for k,v in r.items() if k not in ('ref','error') or v})[:int(os.environ.get('W','700'))])
            if os.environ.get('READ'): print('   assumed',json.dumps(rd.get('assumed'))[:600],'\n   not_used',json.dumps(rd.get('not_used'))[:400],'\n   understood',json.dumps(rd.get('understood')))
