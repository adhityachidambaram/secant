"""Honest edits lower the total, ledger and report agree to the cent; the alert only says 'unusual'."""
import sys; sys.path.insert(0,'/root/w/scripts'); from inter import *
import collections
for L in map(int,sys.argv[1:]):
    c=collections.Counter()
    for s in range(4):
        p=case(f'/root/w/b9/{L}_{s}',[],[f'R{i:02d}' for i in range(L)],s); a=json.loads((p/'alert.json').read_text()); a['kind']='unusual_level'; (p/'alert.json').write_text(json.dumps(a))
        x=court.investigate(p); c[x['verdict'],x['band'],x['root']]+=1
    print(L,'honest edits:',dict(c))
