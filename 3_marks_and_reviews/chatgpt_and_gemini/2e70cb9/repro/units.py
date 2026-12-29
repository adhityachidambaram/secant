import sys,time,random; sys.path.insert(0,'/root/w/repo')
from secant_court.mechanism import acts,fit
from secant_court.bundle import not_addable
from secant_court.sqlguard import inspect
from ingest.anything.spans import pod_names,as_services
from secant_court.paths import Span,asks_again
for s in ('Update the dashboard and bump the framework','Update the dashboard; bump the framework','Upgrade monitoring agent','Re-architected persistence layer mapping'): print('acts',s,'->',acts(dict(summary=s)))
for c in ('averageRevenue','weighted_avg_price','pct_change','ratio_cnt','moyenne','avgprice','share_count','orders_per_day','paid_share'): print('not_addable',c,not_addable(c))
for q in ("SELECT 1 AS a; ATTACH ':memory:' AS p","SELECT * FROM t WHERE user = 'x'","SELECT user AS u","SELECT system_user","SELECT current_catalog() AS c","SELECT * FROM read_csv('/etc/passwd')","SELECT getenv('HOME')"):
    e=inspect(q); print('sqlguard',q,'->',e)
print(pod_names({'app-v1-abc12','app-v1-def34'},{'app'}), pod_names({'api-a1b2c-abcde','api-f3e4d-abcde','order-history'},{'api','order'}))
print(as_services([(0.0,'api-a1b2c-abcde_requests-total',100.0),(0.0,'api-f3e4d-abcde_requests-total',200.0)],{'api'}))
print('N4 example fires:',0.12>2*0.05+0.02)
sp=[]
for i in range(100000):
    sp.append(Span(f't{i}','front',float(i),.05,id=f'a{i}')); sp.append(Span(f't{i}','store',i+.01,.005,id=f'b{i}',parent=f'a{i}')); sp.append(Span(f't{i}','cart',i+.02,.005,id=f'c{i}',parent=f'a{i}'))
t=time.time(); asks_again(sp,50000.0); print('asks_again on 300,000 spans',round(time.time()-t,2),'s')
import re; t=time.time(); [re.sub(r'\d+','#',('1a'*100)) for _ in range(100000)]; print('digit rule, 100,000 lines',round(time.time()-t,2),'s')
