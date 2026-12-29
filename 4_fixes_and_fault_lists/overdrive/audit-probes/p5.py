import sys; sys.path.insert(0,'/root/w/scripts'); from mk import *
from ingest.anything import spans
B='/root/w/b5/'
txt='\n'.join(f'# TYPE http_requests_total counter\nhttp_requests_total{{service="pay",code="500"}} {k*30}\nhttp_requests_total{{service="pay",code="200"}} {k*1000} ' for k in (3,))
print('prometheus labels:',spans.prometheus_text(txt,1.0))
print('plain span status=ERROR:',spans._plain([dict(trace='t',service='a',start=1.0,duration_ms=5,status='ERROR'),dict(trace='t',service='a',start=1.0,duration_ms=5,status='DEADLINE_EXCEEDED')]))
print('otlp error with http 200:',[s['status'] for s in spans._otlp({'resourceSpans':[{'resource':{'attributes':[{'key':'service.name','value':{'stringValue':'a'}}]},'scopeSpans':[{'spans':[{'traceId':'1','spanId':'2','startTimeUnixNano':'1000000000','endTimeUnixNano':'2000000000','status':{'code':2},'attributes':[{'key':'http.status_code','value':{'intValue':'200'}}]},{'traceId':'1','spanId':'3','startTimeUnixNano':'1000000000','endTimeUnixNano':'2000000000','status':{'code':2},'attributes':[{'key':'rpc.grpc.status_code','value':{'intValue':'0'}}]}]}]}]})])
from secant_court import paths
def S(t,s,i,p,st=0,at=0.0): return paths.Span(t,s,at,0.1,st,i,p)
def tr(f):
    try: return f()
    except BaseException as e: return f'RAISES {type(e).__name__}'
base=[S(f't{k}','a',f'{k}','',0,k) for k in range(20)]
print('span that is its own parent:',str(tr(lambda: paths.follow(base+[S('x','a','9','9',0,3)],10.0)))[:80])
print('two spans parents of each other:',str(tr(lambda: paths.follow(base+[S('x','a','1','2',0,3),S('x','a','2','1',0,3.01)],10.0)))[:80])
import time
for n in (500,1500):
    sp=base+[paths.Span('big','s%d'%(k%7),5+k*1e-4,2.0,0,'','') for k in range(n)]
    t=time.time(); paths.follow(sp,10.0); print(f'one request with {n} spans without parents: {time.time()-t:.1f}s')
sp=base+[S('deep','a',str(k),str(k-1),0,3+k*1e-4) for k in range(1,1500)]
print('1,500 nested spans of one service:',str(tr(lambda: paths.follow(sp,10.0)))[:80])
