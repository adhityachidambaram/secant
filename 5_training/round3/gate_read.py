import json
from pathlib import Path
from final import exact
D=Path.home()/'data/r3'; tot=[0]*6
B={'Tea':'tea_r6','Pet':'petall_r6','Soc':'real_r6','Hot':'hotel_r6','TkD':'dejavud_r6'}
for s,b in B.items():
    a={c['case']:c for c in json.loads((D/f'{b}.json').read_text())['cases']}; n={c['case']:c for c in json.loads((D/f'loo_{s}.json').read_text())['cases']}
    o=[c for c in n if not n[c]['healthy']]; q=[c for c in n if n[c]['healthy']]
    w=sum(bool(n[c]['right'])>bool(a[c]['right']) for c in o); l=sum(bool(n[c]['right'])<bool(a[c]['right']) for c in o)
    r=[sum(bool(a[c]['right']) for c in o),sum(bool(n[c]['right']) for c in o),w,l,sum(a[c]['named'] for c in q),sum(n[c]['named'] for c in q)]; tot=[x+y for x,y in zip(tot,r)]
    print(s,len(o),f"{r[0]}->{r[1]} won {w} lost {l} p {exact(w,l):.5f} quiet accused {r[4]}->{r[5]} of {len(q)}, sure and wrong {sum(bool(a[c]['sure_wrong']) for c in o)}->{sum(bool(n[c]['sure_wrong']) for c in o)}")
print('ALL',tot,'p',exact(tot[2],tot[3]))
