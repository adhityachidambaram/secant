"""A1 on round 9, own variants (fresh seeds): the report as CSV, wrong by a factor; how the alert writes its number."""
import sys; sys.path[:0]=['/root/w/repo9','/root/w/s9/ap']; sys.argv=['x']
from mk import *; import collections,tempfile
from pathlib import Path
from ingest.anything.assemble import read_any
from secant_court import court
def al(**k):
    def f(o):
        a=json.loads((o/'alert.json').read_text()); a.update({x:(y(a) if callable(y) else y) for x,y in k.items()}); a={x:y for x,y in a.items() if y is not None}; (o/'alert.json').write_text(json.dumps(a))
    return f
def third(o):
    L=(o/'daily_revenue.csv').read_text().splitlines(); (o/'daily_revenue.csv').write_text('day,currency,revenue\n'+'\n'.join(x.replace(',',',EUR,',1) for x in L[1:]))
def twocur(o):
    L=(o/'daily_revenue.csv').read_text().splitlines(); (o/'daily_revenue.csv').write_text('day,region,revenue\n'+'\n'.join(f"{x.split(',')[0]},{g},{round(float(x.split(',')[1])*s,2)}" for x in L[1:] for g,s in (('EU',.5),('US',.3),('APAC',.2))))
def newname(o): (o/'daily_revenue.csv').rename(o/'fin_dash_export.csv')
V=dict(plain=None,number_as_text=al(observed=lambda a:f"{a['observed']:,.2f}"),rounded_100=al(observed=lambda a:round(a['observed'],-2)),no_number=al(observed=None),only_in_title=al(title=lambda a:f"daily_revenue shows {a['observed']}, looks unusual",observed=None),no_table_name=al(table=None,title='revenue looks unusual'),currency_column=third,row_per_region=twocur,other_file_name=newname)
T=collections.Counter()
for v,x in V.items():
    for f in (1.0,.8,.97,1.4):
        for s in (71,72):
            o=raw_orders(f'/root/w/o9/a1/{v}_{f}_{s}',seed=s,report_factor=f,extra=x)
            with tempfile.TemporaryDirectory() as t:
                try: a=court.investigate(read_any(Path(o),Path(t)/'e')); r=('FINE' if a['verdict']=='FALSE_ALARM' else a['verdict'],a['band'])
                except Exception as e: r=('crash '+type(e).__name__,'')
            T[v,'healthy' if f==1 else 'WRONG x'+str(f),*r]+=1
for k,n in sorted(T.items(),key=str): print(n,k)
