"""A closed day: nothing sold, the ledger says 0 and the report says 0. And a broken day: the ledger says 0 and the report is not 0."""
import sys; sys.path.insert(0,'/root/w/scripts'); from core import *
from secant_court import court
for name,led,rep in (('both 0',0.0,0.0),('ledger 0, report 900',0.0,900.0),('ledger 900, report 0',900.0,0.0)):
    p=native('/root/w/b10/z',[],n=8,rows=40); con=duckdb.connect(str(p/'snapshot.duckdb')); d=days(8)[-1]
    con.execute('delete from orders where day=?',[d]); con.execute('update revenue set revenue=? where day=?',[rep,d]); 
    if name!='both 0': con.execute("insert into orders values (?,1,'R00',900.0)",[d]) 
    con.close()
    l=json.loads((p/'ledger.json').read_text()); l[d]=led; (p/'ledger.json').write_text(json.dumps(l)); a=json.loads((p/'alert.json').read_text()); a.update(kind='unusual_level',observed=rep,expected=led); (p/'alert.json').write_text(json.dumps(a))
    x=court.investigate(p); print(name,'->',x['verdict'],x['band'],x['root'],x.get('why','')[:120],x['reference'],x['severity'])
