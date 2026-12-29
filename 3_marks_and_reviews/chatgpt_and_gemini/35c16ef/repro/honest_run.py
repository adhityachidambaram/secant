import sys,json,collections; from pathlib import Path
sys.path.insert(0,sys.argv[1]); from secant_court import court
T=collections.Counter()
for p in sorted(Path(sys.argv[2]).iterdir()):
    tag=p.name.split('__')[1]; e=(p/'expected.json').read_text(); (p/'expected.json').rename(p.parent.parent/'hx.json') if False else None
    a=court.investigate(p); r='closed as fine' if a['verdict']=='FALSE_ALARM' else a['verdict']+' '+str(a.get('outcome'))+(' names '+a['root'].split(':')[0] if a['root'] else '')
    T[tag,r,a['band'],a['severity']['level']]+=1; print(p.name,a['verdict'],a['root'],a['band'],a.get('outcome'),'|',str(a.get('why'))[:260])
for x,n in sorted(T.items(),key=str): print('T',n,x)
