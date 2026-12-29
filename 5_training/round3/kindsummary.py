import re,sys,glob
for f in sorted(glob.glob(sys.argv[1])):
    for l in open(f):
        if ' RIGHT ' in l:
            name,rest=l.split(' RIGHT '); d={}
            for g,c,v in re.findall(r'([a-z ]+)/(\S+) ([\d.]+)',rest): d.setdefault(g.strip(),{})[c]=float(v)
            thin=lambda x: sum(v for c,v in x.items() if c!='1')/max(len(x)-1,1)
            print(f"{name:14} score {sum(.5*x['1']+.5*thin(x) for x in d.values())/len(d):.4f} "+' | '.join(f"{g} {x['1']:.2f} {thin(x):.2f}" for g,x in d.items()))
