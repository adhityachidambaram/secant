"""A harmless change whose new number also stands in the errors (a status code, a wait time)."""
from v_out import runc,T,B
def say(msg):
    def f(d,t):
        for x in d['logs']:
            m=x.get('message') or x.get('msg')
            if x['service']==t['node'] and x['level']=='ERROR':
                x['message' if 'message' in x else 'msg']=m+msg
    return f
for b,k in (B if __name__=="__main__" else []):
    if k=='wrong_key': continue
    for tag,msg,o,n,s in (('code 500',' (status 500)','max_items: 200','max_items: 500','Show more items on the landing page'),('30 s',' (gave up after 30 s)','slide_seconds: 10','slide_seconds: 30','Slow down the banner slides')):
        for up in (0,1):
            ch=[dict(id='h',summary=s,before=o,after=n,dt=-3000)]+([dict(id='up',summary='Upgrade Python runtime',dt=-60)] if up else [])
            a,_=runc(tag+(' +up' if up else ''),b,ch,edit=say(msg)); T[tag,'with upgrade' if up else 'alone','HARMLESS NAMED' if a['root']=='change:h' else 'service',a['band']]+=1
for k,v in sorted(T.items(),key=str): print('T',v,k)
