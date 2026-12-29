import sys; sys.path.insert(0,'/root/w/scripts'); from mk import *
import csv
B='/root/w/b3/'
def three(o):
    rows=list(csv.reader(open(o/'daily_revenue.csv'))); n={}
    (o/'daily_revenue.csv').write_text('day,revenue,orders\n'+'\n'.join(f'{a},{b},120' for a,b in rows[1:]))
    (o/'queries/daily_revenue.sql').write_text('SELECT order_date AS day, ROUND(SUM(amount),2) AS revenue, COUNT(*) AS orders FROM orders GROUP BY 1')
def noobs(o):
    a=json.loads((o/'alert.json').read_text()); a.pop('observed'); (o/'alert.json').write_text(json.dumps(a))
def duck(o):
    con=duckdb.connect(str(o/'warehouse.duckdb'))
    for t in ('orders','daily_revenue'):
        con.execute(f"create table {t} as select * from read_csv_auto('{o}/{t}.csv')"); (o/f'{t}.csv').unlink()
    con.close()
def says(o):
    a=json.loads((o/'alert.json').read_text()); a['title']='daily_revenue does not match the finance ledger'; (o/'alert.json').write_text(json.dumps(a))
for s in (1,2):
    for name,x in (('two_columns',None),('three_columns',three),('no_observed',noobs),('in_duckdb',duck),('alert_says_mismatch',says)):
        for f in (.8,.3,1.4) if s==1 else (.8,):
            raw_orders(f'{B}{name}_x{f}_s{s}',seed=s,report_factor=f,extra=x)
